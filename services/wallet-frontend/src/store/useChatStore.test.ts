import { describe, it, expect, beforeEach, vi } from "vitest";
import { useChatStore, type ChatCardMessage } from "./useChatStore";
import { chatService } from "../services/chat";
import type {
	ChatStreamCallbacks,
	VoiceCallCallbacks,
} from "../services/chat/IChatService";

vi.mock("../services/chat", () => ({
	chatService: {
		sendMessage: vi.fn(),
		answerCard: vi.fn(),
		startVoiceCall: vi.fn(),
		newChat: vi.fn().mockResolvedValue(undefined),
	},
}));

const CARD = {
	card_id: "housing.costs",
	question: "Wie hoch ist Ihre Miete?",
	inputs: [{ field: "rent_total", kind: "amount", label: "Miete" }],
};

const ARGS = { card: { fields: ["rent_total"] } };

const showCard = (card: unknown = CARD) =>
	vi
		.mocked(chatService.sendMessage)
		.mockImplementation(async ({ onResponse, onCard, onDone }) => {
			onResponse("Kurz zu Ihrer Wohnung:");
			onCard?.({
				interruptId: "int-call_card",
				toolCallId: "call_card",
				card,
				args: ARGS,
			});
			onDone();
		});

const cards = () =>
	useChatStore
		.getState()
		.messages.filter((m): m is ChatCardMessage => m.role === "card");

describe("useChatStore", () => {
	beforeEach(() => {
		useChatStore.getState().reset();
		vi.clearAllMocks();
	});

	it("should clear messages and invoke chatService.newChat on newChat()", async () => {
		useChatStore.setState({
			messages: [
				{ id: "1", role: "user", content: "Hello" },
				{ id: "2", role: "assistant", content: "Hi" },
			],
		});

		expect(useChatStore.getState().messages.length).toBe(2);

		await useChatStore.getState().newChat();

		expect(chatService.newChat).toHaveBeenCalledOnce();
		expect(useChatStore.getState().messages.length).toBe(0);
		expect(useChatStore.getState().isLoading).toBe(false);
		expect(useChatStore.getState().error).toBeNull();
	});

	it("hangs up a call and waits for its save before starting a new chat", async () => {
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
		const onEnd = vi.fn();
		await useChatStore.getState().startVoiceCall(onEnd);

		const started = useChatStore.getState().newChat();
		callbacks.onTranscript(0, "user", "Hallo");

		expect(hangUp).toHaveBeenCalledOnce();
		expect(onEnd).toHaveBeenCalledWith(false);
		expect(useChatStore.getState().messages).toEqual([]);
		await Promise.resolve();
		expect(chatService.newChat).not.toHaveBeenCalled();

		saved();
		await started;
		expect(chatService.newChat).toHaveBeenCalledOnce();
	});

	it("waits for the save of a call hung up by hand before starting a new chat", async () => {
		let saved!: () => void;
		const stop = vi.fn(
			() =>
				new Promise<void>((resolve) => {
					saved = resolve;
				}),
		);
		vi.mocked(chatService.startVoiceCall).mockImplementationOnce(
			async () => stop,
		);
		const onEnd = vi.fn();
		const hangUp = await useChatStore.getState().startVoiceCall(onEnd);

		void hangUp();
		const started = useChatStore.getState().newChat();
		await Promise.resolve();
		expect(stop).toHaveBeenCalledOnce();
		expect(onEnd).not.toHaveBeenCalled();
		expect(chatService.newChat).not.toHaveBeenCalled();

		saved();
		await started;
		expect(chatService.newChat).toHaveBeenCalledOnce();
	});

	it("ends the call on reset and drops its late transcripts", async () => {
		let callbacks!: VoiceCallCallbacks;
		const stop = vi.fn(async () => {});
		vi.mocked(chatService.startVoiceCall).mockImplementationOnce(async (c) => {
			callbacks = c;
			return stop;
		});
		await useChatStore.getState().startVoiceCall(vi.fn());

		useChatStore.getState().reset();
		callbacks.onTranscript(0, "user", "Hallo");

		expect(stop).toHaveBeenCalledOnce();
		expect(useChatStore.getState().messages).toEqual([]);
	});

	it("closes open cards only once the call is ready", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Weiter");
		let callbacks!: VoiceCallCallbacks;
		vi.mocked(chatService.startVoiceCall).mockImplementationOnce(async (c) => {
			callbacks = c;
			return async () => {};
		});

		await useChatStore.getState().startVoiceCall(vi.fn());
		expect(cards()[0].closed).toBeUndefined();

		callbacks.onReady();
		expect(cards()[0].closed).toBe(true);
	});

	it("adds a card after the assistant text when the run waits on one", async () => {
		showCard();

		await useChatStore.getState().sendMessage("Wohnkosten");

		expect(useChatStore.getState().messages.map((m) => m.role)).toEqual([
			"user",
			"assistant",
			"card",
		]);
		expect(cards()[0]).toMatchObject({
			toolCallId: "call_card",
			interruptId: "int-call_card",
			args: ARGS,
			card: CARD,
		});
		expect(cards()[0].answer).toBeUndefined();
	});

	it("ignores cards that are not valid", async () => {
		showCard({ card_id: "housing.costs" });

		await useChatStore.getState().sendMessage("Wohnkosten");

		expect(cards()).toEqual([]);
	});

	it("resumes the run with the card answer and keeps it on the card", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onResponse, onDone }: ChatStreamCallbacks) => {
				onResponse("Danke, gespeichert.");
				onDone();
			},
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 520 });

		expect(chatService.answerCard).toHaveBeenCalledWith(
			expect.objectContaining({
				interruptId: "int-call_card",
				args: ARGS,
				values: { rent_total: 520 },
			}),
		);
		expect(cards()[0].answer).toEqual({ rent_total: 520 });
		expect(useChatStore.getState().messages.at(-1)).toMatchObject({
			role: "assistant",
			content: "Danke, gespeichert.",
		});
	});

	it("answers a card only once", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onDone }: ChatStreamCallbacks) => onDone(),
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });
		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });

		expect(chatService.answerCard).toHaveBeenCalledOnce();
	});

	it("reopens the card when sending the answer fails", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onError }: ChatStreamCallbacks) => onError("Network down"),
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });

		expect(cards()[0].answer).toBeUndefined();
		expect(useChatStore.getState().error).toBe("Network down");
	});

	it("keeps the answer when the reply fails after the server saved it", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onRunStarted, onToolResult, onError }: ChatStreamCallbacks) => {
				onRunStarted?.();
				onToolResult?.("call_card", false);
				onError("Streaming Error");
			},
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });

		expect(cards()[0].answer).toEqual({ rent_total: 1 });
	});

	it("reopens the card when the run fails before the answer is saved", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onRunStarted, onError }: ChatStreamCallbacks) => {
				onRunStarted?.();
				onError("Streaming Error");
			},
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });

		expect(cards()[0]).toMatchObject({ answer: undefined, closed: false });
	});

	it("closes a card the server no longer takes an answer for", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({ onError }: ChatStreamCallbacks) =>
				onError("This card has already been answered", 409),
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: 1 });

		expect(cards()[0]).toMatchObject({ answer: undefined, closed: true });
	});

	it("closes open cards once a typed message reaches the server", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.sendMessage).mockImplementation(
			async ({ onRunStarted, onDone }: ChatStreamCallbacks) => {
				onRunStarted?.();
				onDone();
			},
		);

		await useChatStore.getState().sendMessage("Lieber so: 520 Euro");

		expect(cards()[0].closed).toBe(true);
	});

	it("closes a card whose answer the server rejected", async () => {
		showCard();
		await useChatStore.getState().sendMessage("Wohnkosten");
		vi.mocked(chatService.answerCard).mockImplementation(
			async ({
				onRunStarted,
				onToolResult,
				onResponse,
				onDone,
			}: ChatStreamCallbacks) => {
				onRunStarted?.();
				onToolResult?.("call_card", true);
				onResponse("Da fehlt noch die Miete.");
				onDone();
			},
		);

		await useChatStore.getState().answerCard("call_card", { rent_total: -1 });

		expect(cards()[0]).toMatchObject({ answer: undefined, closed: true });
	});
});
