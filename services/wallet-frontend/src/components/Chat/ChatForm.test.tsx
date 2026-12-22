import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ChatForm } from "./ChatForm";
import { chatService, type VoiceCallCallbacks } from "../../services/chat";
import { useChatStore } from "../../store/useChatStore";

vi.mock("../../services/chat", () => ({
	chatService: {
		startTranscription: vi.fn(),
		startVoiceCall: vi.fn(),
	},
}));

interface PendingTranscription {
	onText: (utterance: string, final: boolean) => void;
	onEnd: (failed: boolean) => void;
	stop: ReturnType<typeof vi.fn>;
	resolve: () => void;
	reject: (error?: unknown) => void;
}

function mockPendingTranscription(): PendingTranscription {
	let onText!: (utterance: string, final: boolean) => void;
	let onEnd!: (failed: boolean) => void;
	let resolvePromise!: (stop: () => void) => void;
	let rejectPromise!: (error?: unknown) => void;
	const stop = vi.fn();

	vi.mocked(chatService.startTranscription).mockImplementationOnce(
		(textCb, endCb) => {
			onText = textCb;
			onEnd = endCb;
			return new Promise((resolve, reject) => {
				resolvePromise = resolve;
				rejectPromise = reject;
			});
		},
	);

	return {
		get onText() {
			return onText;
		},
		get onEnd() {
			return onEnd;
		},
		stop,
		resolve: () => resolvePromise(stop),
		reject: (error = new Error("denied")) => rejectPromise(error),
	};
}

function renderChatForm(submitUserMessage = vi.fn()) {
	render(
		<MemoryRouter>
			<ChatForm submitUserMessage={submitUserMessage} />
		</MemoryRouter>,
	);
	return {
		submitUserMessage,
		input: screen.getByTestId("chat-input") as HTMLTextAreaElement,
		mic: screen.getByTestId("chat-mic"),
		send: screen.getByTestId("chat-send"),
		call: screen.getByTestId("chat-call"),
	};
}

describe("ChatForm", () => {
	beforeEach(() => {
		vi.clearAllMocks();
	});

	it("locks edits while mic permission is pending without showing active recording state", async () => {
		const pending = mockPendingTranscription();
		const { input, mic } = renderChatForm();

		fireEvent.change(input, { target: { value: "Hallo" } });
		fireEvent.click(mic);

		// Pending permission: textarea is read-only, but active recording UI is still off
		expect(input).toHaveAttribute("readonly");
		expect(mic).toHaveAttribute("aria-pressed", "false");
		expect(mic).toHaveAttribute("aria-label", "record");

		// Edits during pending permission are prevented so nothing is lost when transcripts arrive
		fireEvent.change(input, { target: { value: "Hallo extra" } });
		expect(input).toHaveValue("Hallo");

		await act(async () => {
			pending.resolve();
		});

		expect(input).toHaveAttribute("readonly");
		expect(mic).toHaveAttribute("aria-pressed", "true");
		expect(mic).toHaveAttribute("aria-label", "stop_recording");

		act(() => {
			pending.onText("Welt", true);
		});

		expect(input).toHaveValue("Hallo Welt");
	});

	it("restores editing and shows an error when mic permission is rejected", async () => {
		const pending = mockPendingTranscription();
		const { input, mic } = renderChatForm();

		fireEvent.click(mic);
		expect(input).toHaveAttribute("readonly");

		await act(async () => {
			pending.reject();
		});

		expect(input).not.toHaveAttribute("readonly");
		expect(mic).toHaveAttribute("aria-pressed", "false");
		expect(screen.getByRole("alert")).toHaveTextContent("transcribe_error");

		fireEvent.change(input, { target: { value: "Manuelle Eingabe" } });
		expect(input).toHaveValue("Manuelle Eingabe");
	});

	it("restores editing immediately if the draft is submitted while mic permission is pending", async () => {
		const pending = mockPendingTranscription();
		const { input, mic, send, submitUserMessage } = renderChatForm();

		fireEvent.change(input, { target: { value: "Schon fertig" } });
		fireEvent.click(mic);
		expect(input).toHaveAttribute("readonly");

		fireEvent.click(send);

		expect(submitUserMessage).toHaveBeenCalledWith("Schon fertig");
		expect(input).toHaveValue("");
		expect(input).not.toHaveAttribute("readonly");

		fireEvent.change(input, { target: { value: "Nächste Frage" } });
		expect(input).toHaveValue("Nächste Frage");

		await act(async () => {
			pending.resolve();
		});

		expect(pending.stop).toHaveBeenCalledTimes(1);
		expect(mic).toHaveAttribute("aria-pressed", "false");
		expect(input).toHaveValue("Nächste Frage");
	});

	it("still applies late post-Stop transcripts if the user has not edited the draft", async () => {
		const pending = mockPendingTranscription();
		const { input, mic } = renderChatForm();

		fireEvent.click(mic);
		await act(async () => {
			pending.resolve();
		});

		act(() => {
			pending.onText("Kann ich", false);
		});
		expect(input).toHaveValue("Kann ich");

		fireEvent.click(mic);
		expect(pending.stop).toHaveBeenCalledTimes(1);
		expect(mic).toHaveAttribute("aria-pressed", "false");
		expect(input).not.toHaveAttribute("readonly");

		act(() => {
			pending.onText("Kann ich Grundsicherung bekommen?", true);
		});

		expect(input).toHaveValue("Kann ich Grundsicherung bekommen?");
	});

	it("protects draft edits made after Stop from late post-Stop transcript updates", async () => {
		const pending = mockPendingTranscription();
		const { input, mic } = renderChatForm();

		fireEvent.click(mic);
		await act(async () => {
			pending.resolve();
		});

		act(() => {
			pending.onText("Kann ich Grundsicherung", false);
		});
		expect(input).toHaveValue("Kann ich Grundsicherung");

		// User clicks Stop, then edits during the 1.5s forwarding window
		fireEvent.click(mic);
		expect(input).not.toHaveAttribute("readonly");

		fireEvent.change(input, {
			target: { value: "Kann ich Wohngeld bekommen?" },
		});
		expect(input).toHaveValue("Kann ich Wohngeld bekommen?");

		// Late transcript from the closing socket must not overwrite the user's edit
		act(() => {
			pending.onText("Kann ich Grundsicherung bekommen?", true);
		});

		expect(input).toHaveValue("Kann ich Wohngeld bekommen?");
	});

	it("locks the input during a call, shows its transcripts and hangs up", async () => {
		useChatStore.setState({ messages: [] });
		let callbacks!: VoiceCallCallbacks;
		let saved!: () => void;
		const hangUp = vi.fn(
			() =>
				new Promise<void>((resolve) => {
					saved = resolve;
				}),
		);
		vi.mocked(chatService.startVoiceCall).mockImplementationOnce(async (c) => {
			callbacks = c;
			return hangUp;
		});
		const { input, mic, call } = renderChatForm();

		await act(async () => {
			fireEvent.click(call);
		});

		expect(call).toHaveAttribute("aria-pressed", "true");
		expect(input).toBeDisabled();
		expect(mic).toBeDisabled();

		act(() => {
			callbacks.onTranscript(0, "user", "Kann ich");
			callbacks.onTranscript(0, "user", "Kann ich Grundsicherung bekommen?");
			callbacks.onTranscript(1, "assistant", "Ja, vielleicht.");
		});
		expect(
			useChatStore
				.getState()
				.messages.map((m) => [m.role, "content" in m && m.content]),
		).toEqual([
			["user", "Kann ich Grundsicherung bekommen?"],
			["assistant", "Ja, vielleicht."],
		]);

		fireEvent.click(call);

		expect(hangUp).toHaveBeenCalledOnce();
		expect(call).toHaveAttribute("aria-pressed", "false");
		expect(call).toBeDisabled();
		expect(input).toBeDisabled();

		await act(async () => {
			saved();
		});
		expect(call).not.toBeDisabled();
		expect(input).not.toBeDisabled();
	});

	it("shows an error when the call drops", async () => {
		let callbacks!: VoiceCallCallbacks;
		vi.mocked(chatService.startVoiceCall).mockImplementationOnce(async (c) => {
			callbacks = c;
			return async () => {};
		});
		const { call } = renderChatForm();

		await act(async () => {
			fireEvent.click(call);
		});
		act(() => {
			callbacks.onEnd(true);
		});

		expect(call).toHaveAttribute("aria-pressed", "false");
		expect(screen.getByRole("alert")).toHaveTextContent("call_error");
	});
});
