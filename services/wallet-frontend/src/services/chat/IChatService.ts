/** A card the assistant showed; the run waits for its answer. */
export interface ChatCardInterrupt {
	interruptId: string;
	toolCallId: string;
	/** The card to render, as the server built it. */
	card: unknown;
	/** The card's call arguments, sent back with the answer. */
	args: Record<string, unknown>;
}

export interface ChatStreamCallbacks {
	onResponse: (response: string) => void;
	onCard?: (card: ChatCardInterrupt) => void;
	/** A tool call of the run returned: for a card, whether its answer was saved or rejected. */
	onToolResult?: (toolCallId: string, failed: boolean) => void;
	onRunStarted?: () => void;
	onDone: () => void;
	onError: (error: string, status?: number) => void;
	signal?: AbortSignal;
}

export interface SendMessageOptions extends ChatStreamCallbacks {
	content: string;
}

export interface AnswerCardOptions extends ChatStreamCallbacks {
	interruptId: string;
	args: Record<string, unknown>;
	values: Record<string, unknown>;
}

export interface VoiceCallCallbacks {
	/** The transcript so far of one spoken turn; `index` tells the turns apart. */
	onTranscript: (
		index: number,
		speaker: "user" | "assistant",
		text: string,
	) => void;
	/** The server reached the model; from here on the call answers the open cards. */
	onReady: () => void;
	/** The call ended without the user hanging up. */
	onEnd: (failed: boolean) => void;
}

export interface IChatService {
	sendMessage(options: SendMessageOptions): Promise<void>;
	/** Resumes the run that waits on a card with the values the user clicked. */
	answerCard(options: AnswerCardOptions): Promise<void>;
	newChat(): Promise<void>;
	/** Klaro's first message, only in the user's first chat. */
	greeting(): Promise<string | null>;
	startTranscription(
		onText: (utterance: string, final: boolean) => void,
		onEnd: (failed: boolean) => void,
	): Promise<() => void>;
	/** Opens a voice call with the assistant; resolves to the function that hangs up, which resolves once the call is saved. */
	startVoiceCall(callbacks: VoiceCallCallbacks): Promise<() => Promise<void>>;
}
