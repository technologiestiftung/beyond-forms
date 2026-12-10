import { HttpAgent, type Message } from "@ag-ui/client";
import type {
	ChatStreamCallbacks,
	IChatService,
	SendMessageOptions,
	SendToolResultOptions,
} from "./IChatService";
import { env } from "../../config/env.config";
import { useAuthStore } from "../../store/useAuthStore";

function authHeader(): Record<string, string> {
	const token = useAuthStore.getState().token;
	return token ? { Authorization: `Bearer ${token}` } : {};
}

function errorStatus(error: unknown): number | undefined {
	const status = (error as { status?: unknown } | null)?.status;
	return typeof status === "number" ? status : undefined;
}

function errorMessage(error: unknown): string {
	if (!(error instanceof Error)) {
		return "Network error";
	}
	const detail = (error as Error & { payload?: { detail?: unknown } }).payload
		?.detail;
	if (typeof detail === "string") {
		return detail;
	}
	if (Array.isArray(detail)) {
		return detail
			.map((item: Record<string, unknown>) => item?.msg || JSON.stringify(item))
			.join(", ");
	}
	return error.message;
}

// the backend relays 24 kHz 16-bit PCM to Gemini Live; 100 ms per message keeps the socket quiet
const PCM_WORKLET = `registerProcessor("pcm16", class extends AudioWorkletProcessor {
				buffer = new Int16Array(2400);
				length = 0;
				process([input]) {
					for (const sample of input[0] ?? []) {
						this.buffer[this.length++] = Math.max(-1, Math.min(1, sample)) * 0x7fff;
						if (this.length === this.buffer.length) {
							this.port.postMessage(this.buffer.slice().buffer);
							this.length = 0;
						}
					}
					return true;
				}
			});`;

function wsBaseUrl(): string {
	return env.VITE_API_URL.startsWith("http")
		? env.VITE_API_URL.replace(/^http/, "ws")
		: `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}${env.VITE_API_URL}`;
}

export class HttpChatService implements IChatService {
	async sendMessage(options: SendMessageOptions): Promise<void> {
		await this.run(
			{ id: crypto.randomUUID(), role: "user", content: options.content },
			options,
		);
	}

	async sendToolResult(options: SendToolResultOptions): Promise<void> {
		await this.run(
			{
				id: crypto.randomUUID(),
				role: "tool",
				toolCallId: options.toolCallId,
				content: options.content,
			},
			options,
		);
	}

	private async run(
		message: Message,
		callbacks: ChatStreamCallbacks,
	): Promise<void> {
		const { onResponse, onToolCall, onRunStarted, onDone, onError, signal } =
			callbacks;
		if (signal?.aborted) {
			return;
		}

		const agent = new HttpAgent({
			url: `${env.VITE_API_URL}/chat/stream`,
			headers: authHeader(),
			fetch: (url, init) => fetch(url, { ...init, credentials: "include" }),
		});
		agent.addMessage(message);

		const abortController = new AbortController();
		signal?.addEventListener("abort", () => abortController.abort(), {
			once: true,
		});

		let text = "";
		let settled = false;
		const fail = (reason: string, status?: number) => {
			if (settled || signal?.aborted) {
				return;
			}
			settled = true;
			onError(reason, status);
		};

		try {
			await agent.runAgent(
				{ abortController },
				{
					onRunStartedEvent: () => onRunStarted?.(),
					// one tool round = one assistant message; keep them in one bubble
					onTextMessageStartEvent: () => {
						if (text) {
							text += "\n\n";
						}
					},
					onTextMessageContentEvent: ({ event }) => {
						text += event.delta;
						onResponse(text);
					},
					onToolCallEndEvent: ({ event, toolCallName, toolCallArgs }) => {
						onToolCall?.({
							toolCallId: event.toolCallId,
							name: toolCallName,
							args: toolCallArgs,
						});
					},
					onRunFinishedEvent: () => {
						if (!settled) {
							settled = true;
							onDone();
						}
					},
					onRunErrorEvent: ({ event }) => fail(event.message),
					onRunFailed: ({ error }) =>
						fail(errorMessage(error), errorStatus(error)),
				},
			);
		} catch (e) {
			fail(errorMessage(e), errorStatus(e));
		}

		fail("Stream connection lost before completion");
	}

	async startTranscription(
		onText: (utterance: string, final: boolean) => void,
		onEnd: (failed: boolean) => void,
	): Promise<() => void> {
		const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
		let audio: AudioContext | undefined;
		const stopAudio = () => {
			stream.getTracks().forEach((track) => track.stop());
			void audio?.close();
		};
		const worklet = URL.createObjectURL(
			new Blob([PCM_WORKLET], { type: "text/javascript" }),
		);
		let pcm: AudioWorkletNode;
		try {
			audio = new AudioContext({ sampleRate: 24000 });
			await audio.audioWorklet.addModule(worklet);
			pcm = new AudioWorkletNode(audio, "pcm16");
			audio.createMediaStreamSource(stream).connect(pcm);
		} catch (e) {
			stopAudio();
			throw e;
		} finally {
			URL.revokeObjectURL(worklet);
		}

		const token = useAuthStore.getState().token ?? "";
		const socket = new WebSocket(
			`${wsBaseUrl()}/ws/transcribe?token=${encodeURIComponent(token)}`,
		);
		let stopped = false;
		socket.onclose = (e) => {
			if (!stopped) {
				onEnd(e.code !== 1000);
			}
		};
		socket.onmessage = (e) => {
			const { text, final } = JSON.parse(e.data);
			onText(text, final);
		};
		pcm.port.onmessage = (e: MessageEvent<ArrayBuffer>) => {
			if (socket.readyState === WebSocket.OPEN) {
				socket.send(e.data);
			}
		};

		return () => {
			stopped = true;
			stopAudio();
			// the last words are still in flight when the user stops
			setTimeout(() => socket.close(), 1500);
		};
	}

	async newChat(): Promise<void> {
		const response = await fetch(`${env.VITE_API_URL}/chat/new`, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				Accept: "application/json",
				...authHeader(),
			},
			credentials: "include",
		});
		if (!response.ok) {
			throw new Error("Failed to start new chat session");
		}
	}
}
