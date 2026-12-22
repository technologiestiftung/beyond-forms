import type {
	AnswerCardOptions,
	IChatService,
	SendMessageOptions,
	VoiceCallCallbacks,
} from "./IChatService";

const MOCK_REPLIES = [
	"Das kann ich Dir gern erklären. Grundsicherung richtet sich u. a. an Personen, die erwerbsgemindert sind und Hilfe zum Lebensunterhalt brauchen.",
	"Hier ein kurzer Überblick: Du kannst Schritte im Profil ergänzen und fehlende Angaben nachreichen.",
	"Ich bin eine Demo-Antwort. Sobald das Backend verbunden ist, ersetzt diese Nachricht die echte KI-Antwort.",
];

/**
 * Local mock: returns a canned assistant reply as a single synchronous response.
 */
export class MockChatService implements IChatService {
	private replyIndex = 0;
	private chatStarted = false;
	private firstChatClosed = false;

	async sendMessage(options: SendMessageOptions): Promise<void> {
		const { onResponse, onDone, onError, signal } = options;
		if (signal?.aborted) {
			onError("Aborted");
			return;
		}
		const text =
			MOCK_REPLIES[this.replyIndex % MOCK_REPLIES.length] ?? MOCK_REPLIES[0];
		this.replyIndex += 1;
		this.chatStarted = true;

		onResponse(text);
		onDone();
	}

	async answerCard(options: AnswerCardOptions): Promise<void> {
		this.chatStarted = true;
		options.onResponse("Danke, das habe ich gespeichert.");
		options.onDone();
	}

	async startTranscription(
		onText: (utterance: string, final: boolean) => void,
		onEnd: (failed: boolean) => void,
	): Promise<() => void> {
		const words = ["Kann", "ich", "Grundsicherung", "bekommen?"];
		let count = 0;
		const timer = setInterval(() => {
			if (count < words.length) {
				count += 1;
				onText(words.slice(0, count).join(" "), count === words.length);
			} else {
				clearInterval(timer);
				onEnd(false);
			}
		}, 300);
		return () => clearInterval(timer);
	}

	async startVoiceCall({
		onTranscript,
		onReady,
		onEnd,
	}: VoiceCallCallbacks): Promise<() => Promise<void>> {
		onReady();
		const turns: ["user" | "assistant", string][] = [
			["user", "Kann ich Grundsicherung bekommen?"],
			["assistant", "Das schauen wir uns gemeinsam an. Wie alt bist Du?"],
		];
		let index = 0;
		const timer = setInterval(() => {
			if (index < turns.length) {
				onTranscript(index, ...turns[index]);
				index += 1;
			} else {
				clearInterval(timer);
				onEnd(false);
			}
		}, 600);
		return async () => clearInterval(timer);
	}

	async greeting(): Promise<string | null> {
		if (this.firstChatClosed) return null;
		return "## Hallo, ich bin **Klaro**\n\nDas ist eine Demo-Begrüßung.";
	}

	async newChat(): Promise<void> {
		this.replyIndex = 0;
		this.firstChatClosed ||= this.chatStarted;
		await new Promise((resolve) => setTimeout(resolve, 100));
	}
}
