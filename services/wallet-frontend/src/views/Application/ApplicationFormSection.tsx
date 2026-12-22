import React, { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQueryClient } from "@tanstack/react-query";
import { AlertCircle, Loader2 } from "lucide-react";
import { PageContainer } from "../../components/Layout/PageContainer";
import { ChatCard } from "../../components/Chat/ChatCard";
import type { ChatCardMessage } from "../../store/useChatStore";
import type {
	ChatCardInput,
	ChatCardValue,
} from "../../schemas/chatCard.schema";
import {
	answerWizard,
	askedBySectionPage,
	continueWizard,
	fetchWizardState,
	formPart,
	wizardLocationState,
	type WizardField,
	type WizardInput,
} from "../../utils/wizard";

type AskableField = WizardField & { input: WizardInput };

/** Questions per card, so a long section comes a few at a time. */
const CARD_SIZE = 4;

const humanize = (key: string) =>
	key.charAt(0).toUpperCase() + key.slice(1).replaceAll("_", " ");

/** The next card: the first person's next few open fields this page asks. */
const nextCard = (fields: WizardField[], done: string[]) => {
	const askable = fields.filter(
		(field): field is AskableField =>
			field.input !== null && askedBySectionPage(field.path, done),
	);
	const person = askable[0]?.person;
	const unique = new Map(
		askable
			.filter((field) => field.person === person)
			.map((field) => [field.input?.key, field]),
	);
	return { person, fields: [...unique.values()].slice(0, CARD_SIZE) };
};

/** A form section the section wizards don't ask, or the fields of one they leave open. */
export const ApplicationFormSection: React.FC = () => {
	const { t } = useTranslation("form");
	const navigate = useNavigate();
	const location = useLocation();
	const queryClient = useQueryClient();
	const { section = "" } = useParams();
	const { wizardDone = [] } = wizardLocationState(location.state);
	const [fields, setFields] = useState<WizardField[] | null>(null);
	const [errors, setErrors] = useState<string[]>([]);
	const [saving, setSaving] = useState(false);

	const leave = useCallback(
		() => continueWizard(navigate, wizardDone, formPart(section)),
		// wizardDone comes from the location state, which this page doesn't change
		// eslint-disable-next-line react-hooks/exhaustive-deps
		[navigate, section],
	);

	const load = useCallback(async () => {
		try {
			const state = await fetchWizardState(section);
			setFields(state.fields);
		} catch {
			setErrors([t("errors.unavailable")]);
		}
	}, [section, t]);

	useEffect(() => {
		setFields(null);
		void load();
	}, [load]);

	const card = fields ? nextCard(fields, wizardDone) : null;
	const sectionDone = card !== null && card.fields.length === 0;

	useEffect(() => {
		if (sectionDone) {
			void leave();
		}
	}, [sectionDone, leave]);

	const submit = async (values: Record<string, ChatCardValue>) => {
		if (!card?.person) {
			return;
		}
		setSaving(true);
		setErrors([]);
		const rejected = await answerWizard(
			card.fields.map((field) => field.field),
			card.person,
			values,
		);
		if (rejected.length) {
			setErrors(rejected);
		} else {
			await queryClient.invalidateQueries({ queryKey: ["profile"] });
			await load();
		}
		setSaving(false);
	};

	const option = (field: string, value: ChatCardValue) =>
		typeof value === "boolean"
			? t(`options.boolean.${value}`)
			: t(`options.${field}.${value}`, { defaultValue: String(value) });

	const message: ChatCardMessage | null = card?.fields.length
		? {
				id: card.fields.map((field) => field.path).join(","),
				role: "card",
				toolCallId: `wizard-${section}`,
				interruptId: "",
				args: {},
				card: {
					card_id: section,
					question: t(`person.${card.person}`),
					inputs: card.fields.map(({ field, input }): ChatCardInput => {
						const { key, kind, options, options_source, optional } = input;
						return {
							field: key,
							kind,
							label: t(`fields.${key}`, { defaultValue: humanize(key) }),
							optional,
							options_source,
							options: options?.map((value) => ({
								value,
								label: option(field, value),
							})),
						};
					}),
				},
			}
		: null;

	return (
		<PageContainer
			topBarProps={{
				onBack: () => navigate(-1),
				showLanguageSwitcher: true,
				className: "lg:max-w-[1152px] lg:px-8 xl:px-16 lg:pt-4",
			}}
			contentClassName="lg:max-w-[1152px] lg:px-8 xl:px-16 lg:pb-16"
		>
			<div className="w-full max-w-md flex flex-col gap-5 lg:max-w-180 lg:mx-auto">
				<h1 className="text-2xl font-extrabold text-slate-900 tracking-tight leading-tight text-left lg:text-[2rem] lg:leading-10">
					{t(`sections.${section}`, { defaultValue: humanize(section) })}
				</h1>

				{errors.length > 0 && (
					<div
						role="alert"
						className="p-4 bg-rose-50 border border-rose-100 rounded-2xl flex items-start gap-3 text-rose-900 font-medium text-sm"
					>
						<AlertCircle className="w-5 h-5 shrink-0 text-rose-500" />
						<ul className="text-left">
							{errors.map((error) => (
								<li key={error}>{error}</li>
							))}
						</ul>
					</div>
				)}

				{message ? (
					<ChatCard
						key={message.id}
						message={message}
						disabled={saving}
						onSubmit={(values) => void submit(values)}
					/>
				) : (
					<Loader2
						aria-label={t("loading")}
						className="w-6 h-6 animate-spin text-slate-500 self-center"
					/>
				)}

				<button
					type="button"
					onClick={() => void leave()}
					className="text-sm font-semibold text-slate-500 underline self-center"
				>
					{t("skip")}
				</button>
			</div>
		</PageContainer>
	);
};
