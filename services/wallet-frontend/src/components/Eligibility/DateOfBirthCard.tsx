import React, { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { QuestionLayout } from "./QuestionLayout";
import { questionTipId } from "./questionTipId";

interface DateOfBirthCardProps {
	id: string;
	question: string;
	category: string;
	tip?: string;
	value?: string;
	onChange: (value: string) => void;
	onClear: () => void;
	onNext: () => void;
}

type Part = "day" | "month" | "year";
type Parts = Record<Part, string>;

const FIELDS: { part: Part; maxLength: number; width: string }[] = [
	{ part: "day", maxLength: 2, width: "w-16 lg:w-20" },
	{ part: "month", maxLength: 2, width: "w-16 lg:w-20" },
	{ part: "year", maxLength: 4, width: "w-24 lg:w-28" },
];

const MIN_DATE = "1900-01-01";

const toParts = (iso?: string): Parts => {
	const [year = "", month = "", day = ""] = iso?.split("-") ?? [];
	return { day, month, year };
};

// Returns the ISO date only if the parts form a real calendar date within range.
const toIso = ({ day, month, year }: Parts, maxDate: string) => {
	if (!day || !month || year.length !== 4) return null;
	const iso = `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`;
	const date = new Date(`${iso}T00:00:00Z`);
	if (Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== iso) {
		return null;
	}
	return iso >= MIN_DATE && iso <= maxDate ? iso : null;
};

export const DateOfBirthCard: React.FC<DateOfBirthCardProps> = ({
	id,
	question,
	category,
	tip,
	value,
	onChange,
	onClear,
	onNext,
}) => {
	const { t } = useTranslation();
	const legendRef = useRef<HTMLLegendElement>(null);
	const inputRefs = useRef<Partial<Record<Part, HTMLInputElement | null>>>({});
	const [parts, setParts] = useState<Parts>(() => toParts(value));
	const [prevValue, setPrevValue] = useState(value);
	const tipId = questionTipId(id);

	const maxDate = useMemo(() => new Date().toISOString().slice(0, 10), []);

	if (value !== prevValue) {
		setPrevValue(value);
		if (value && value !== toIso(parts, maxDate)) {
			setParts(toParts(value));
		}
	}

	useEffect(() => {
		legendRef.current?.focus();
	}, [id]);

	const complete = !!parts.day && !!parts.month && parts.year.length === 4;
	const invalid = complete && !toIso(parts, maxDate);
	const errorId = `${id}-dob-error`;

	const handlePartChange = (part: Part, maxLength: number, raw: string) => {
		const digits = raw.replace(/\D/g, "").slice(0, maxLength);
		const next = { ...parts, [part]: digits };
		setParts(next);

		const justCompleted =
			parts[part].length < maxLength && digits.length === maxLength;
		if (justCompleted && part !== "year") {
			inputRefs.current[part === "day" ? "month" : "year"]?.focus();
		}

		const iso = toIso(next, maxDate);
		if (iso) onChange(iso);
		else onClear();
	};

	return (
		<QuestionLayout
			id={id}
			category={category}
			tip={tip}
			canSubmit={!!value}
			onSubmit={onNext}
		>
			<fieldset
				className="w-full"
				aria-describedby={tip ? tipId : undefined}
			>
				<legend
					ref={legendRef}
					tabIndex={-1}
					id={`${id}-legend`}
					className="font-bold text-brand-black leading-snug focus:outline-none mb-6 block lg:mb-4 lg:text-h2"
				>
					{question}
				</legend>
				<div className="flex gap-3">
					{FIELDS.map(({ part, maxLength, width }) => (
						<label key={part} className="flex flex-col gap-1 text-sm">
							{t(`questions.dateOfBirth.${part}`)}
							<input
								ref={(el) => {
									inputRefs.current[part] = el;
								}}
								type="text"
								inputMode="numeric"
								autoComplete={`bday-${part}`}
								maxLength={maxLength}
								data-testid={`dob-${part}-input`}
								value={parts[part]}
								onChange={(e) =>
									handlePartChange(part, maxLength, e.target.value)
								}
								aria-invalid={invalid || undefined}
								aria-describedby={invalid ? errorId : undefined}
								className={`${width} h-12 px-3 rounded-xl border-2 border-brand-border/30 text-base text-brand-black bg-white transition-colors hover:border-primary-blue-300 focus:outline-none focus:border-brand-primary lg:h-14 lg:rounded-2xl lg:border-brand-border-subtle lg:bg-brand-bg lg:px-5 lg:text-body-lg lg:focus:border-primary-blue-500 lg:focus:bg-white`}
							/>
						</label>
					))}
				</div>
				{invalid && (
					<p id={errorId} role="alert" className="mt-2 text-sm text-red-600">
						{t("questions.dateOfBirth.invalid")}
					</p>
				)}
			</fieldset>
		</QuestionLayout>
	);
};
