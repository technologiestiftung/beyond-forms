import { HttpAgent, type Message, type ResumeEntry } from "@ag-ui/client";
import type {
	AnswerCardOptions,
	ChatStreamCallbacks,
	IChatService,
	SendMessageOptions,
	VoiceCallCallbacks,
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

/** Server tools report a failure as an object with an `error`. */
function failedToolResult(content: string): boolean {
	try {
		const result: unknown = JSON.parse(content);
		return typeof result === "object" && result !== null && "error" in result;
	} catch {
		return false;
	}
}

// 16-bit PCM in chunks of `samples`
const VOICE_SAVE_TIMEOUT_MS = 5000;

const PCM_WORKLET = `registerProcessor("pcm16", class extends AudioWorkletProcessor {
				constructor(options) {
					super();
					this.buffer = new Int16Array(options.processorOptions.samples);
					this.length = 0;
				}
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

/** Streams the microphone as 16-bit PCM at `sampleRate`, 100 ms per chunk, which keeps the socket quiet. */
async function openMicrophone(
	sampleRate: number,
	onChunk: (chunk: ArrayBuffer) => void,
): Promise<() => void> {
	const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
	let audio: AudioContext | undefined;
	const stop = () => {
		stream.getTracks().forEach((track) => track.stop());
		void audio?.close();
	};
	const worklet = URL.createObjectURL(
		new Blob([PCM_WORKLET], { type: "text/javascript" }),
	);
	try {
		audio = new AudioContext({ sampleRate });
		await audio.audioWorklet.addModule(worklet);
		const pcm = new AudioWorkletNode(audio, "pcm16", {
			processorOptions: { samples: sampleRate / 10 },
		});
		audio.createMediaStreamSource(stream).connect(pcm);
		pcm.port.onmessage = (e: MessageEvent<ArrayBuffer>) => onChunk(e.data);
	} catch (e) {
		stop();
		throw e;
	} finally {
		URL.revokeObjectURL(worklet);
	}
	return stop;
}

function socketUrl(path: string): string {
	const token = useAuthStore.getState().token ?? "";
	return `${wsBaseUrl()}${path}?token=${encodeURIComponent(token)}`;
}

export class HttpChatService implements IChatService {
	async sendMessage(options: SendMessageOptions): Promise<void> {
		await this.run(
			{ id: crypto.randomUUID(), role: "user", content: options.content },
			options,
		);
	}

	async answerCard(options: AnswerCardOptions): Promise<void> {
		await this.run(undefined, options, [
			{
				interruptId: options.interruptId,
				status: "resolved",
				payload: {
					approved: true,
					editedArgs: { ...options.args, values: options.values },
				},
			},
		]);
	}

	private async run(
		message: Message | undefined,
		callbacks: ChatStreamCallbacks,
		resume?: ResumeEntry[],
	): Promise<void> {
		const {
			onResponse,
			onCard,
			onToolResult,
			onRunStarted,
			onDone,
			onError,
			signal,
		} = callbacks;
		if (signal?.aborted) {
			return;
		}

		const agent = new HttpAgent({
			url: `${env.VITE_API_URL}/chat/stream`,
			headers: authHeader(),
			fetch: (url, init) => fetch(url, { ...init, credentials: "include" }),
		});
		if (message) {
			agent.addMessage(message);
		}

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
				{ abortController, resume },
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
					onToolCallResultEvent: ({ event }) =>
						onToolResult?.(
							event.toolCallId,
							typeof event.content === "string" &&
								failedToolResult(event.content),
						),
					onRunFinishedEvent: ({ event }) => {
						// a card pauses the run until the user answers it
						const interrupts =
							event.outcome?.type === "interrupt"
								? event.outcome.interrupts
								: [];
						for (const { id, toolCallId, metadata } of interrupts) {
							if (toolCallId && metadata?.card) {
								onCard?.({
									interruptId: id,
									toolCallId,
									card: metadata.card,
									args: (metadata.args ?? {}) as Record<string, unknown>,
								});
							}
						}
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
		// the backend relays 24 kHz PCM to Gemini Live; chunks only come once the socket below exists
		const stopMicrophone = await openMicrophone(24000, (chunk) => {
			if (socket.readyState === WebSocket.OPEN) {
				socket.send(chunk);
			}
		});
		const socket = new WebSocket(socketUrl("/ws/transcribe"));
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

		return () => {
			stopped = true;
			stopMicrophone();
			// the last words are still in flight when the user stops
			setTimeout(() => socket.close(), 1500);
		};
	}

	async startVoiceCall({
		onTranscript,
		onReady,
		onEnd,
	}: VoiceCallCallbacks): Promise<() => Promise<void>> {
		// Gemini Live takes 16 kHz and speaks 24 kHz; created before any await, while the click still allows playback
		const speaker = new AudioContext({ sampleRate: 24000 });
		const playing = new Set<AudioBufferSourceNode>();
		let playAt = 0;
		const stopMicrophone = await openMicrophone(16000, (chunk) => {
			if (socket.readyState === WebSocket.OPEN) {
				socket.send(chunk);
			}
		}).catch((e) => {
			void speaker.close();
			throw e;
		});
		const hangUp = () => {
			stopMicrophone();
			void speaker.close();
		};

		const socket = new WebSocket(socketUrl("/ws/voice"));
		socket.binaryType = "arraybuffer";
		let stopped = false;
		let closed!: () => void;
		const saved = new Promise<void>((resolve) => {
			closed = resolve;
		});
		socket.onclose = (e) => {
			closed();
			if (!stopped) {
				hangUp();
				onEnd(e.code !== 1000);
			}
		};
		socket.onmessage = (e: MessageEvent<ArrayBuffer | string>) => {
			if (typeof e.data === "string") {
				const message = JSON.parse(e.data);
				if (message.type === "interrupted") {
					// the user cut the reply off: drop what is still queued to play
					playing.forEach((source) => source.stop());
					playAt = 0;
				} else if (message.type === "ready") {
					onReady();
				} else {
					onTranscript(message.index, message.speaker, message.text);
				}
				return;
			}
			const pcm = new Int16Array(e.data);
			const buffer = speaker.createBuffer(1, pcm.length, speaker.sampleRate);
			buffer.getChannelData(0).set(Float32Array.from(pcm, (s) => s / 0x8000));
			const source = speaker.createBufferSource();
			source.buffer = buffer;
			source.connect(speaker.destination);
			playAt = Math.max(playAt, speaker.currentTime);
			source.start(playAt);
			playAt += buffer.duration;
			playing.add(source);
			source.onended = () => playing.delete(source);
		};

		return () => {
			stopped = true;
			hangUp();
			if (socket.readyState === WebSocket.OPEN) {
				socket.send("end");
				setTimeout(() => {
					socket.close();
					closed();
				}, VOICE_SAVE_TIMEOUT_MS);
			} else {
				socket.close();
			}
			return saved;
		};
	}

	async greeting(): Promise<string | null> {
		const response = await fetch(`${env.VITE_API_URL}/chat/greeting`, {
			headers: { Accept: "application/json", ...authHeader() },
			credentials: "include",
		});
		if (!response.ok) {
			throw new Error("Failed to load the greeting");
		}
		const { greeting } = (await response.json()) as {
			greeting: string | null;
		};
		return greeting;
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
