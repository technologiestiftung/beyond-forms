import { AppRoutes } from "../../../constants/routes";
import type { IncomeEntry } from "../../../schemas/profile.schema";
import { nextPageInSection, type WizardState } from "../../../utils/wizard";

export const END_PAGE = 8;

export interface WizardSaveResult {
	data?: { wizard_evaluation?: WizardState | null };
}

/** The next page with an open field from `fallbackPage` on, or END_PAGE once the section is answered. */
export const getNextPage = (
	result: WizardSaveResult,
	fallbackPage: number,
): number =>
	nextPageInSection(result.data?.wizard_evaluation, fallbackPage, {
		route: AppRoutes.ApplicationIncomeAssetsQuestions,
		lastPage: END_PAGE - 1,
	}) ?? END_PAGE;

export const parseAmount = (value: string) => Number(value.replace(",", "."));

export const isInvalidAmount = (value: string) => {
	if (value.trim() === "") {
		return false;
	}
	const amount = parseAmount(value);
	return isNaN(amount) || amount < 0;
};

export const toggleOption = (list: string[], value: string): string[] => {
	if (value === "none") {
		return ["none"];
	}
	return list.includes(value)
		? list.filter((item) => item !== value)
		: [...list.filter((item) => item !== "none"), value];
};

export const isWithoutEmployment = (employmentType: string) =>
	employmentType === "unemployed" || employmentType === "none";

/** The wizard's options and the income line of the form each one fills. */
export const PENSION_INCOME_TYPES: Record<string, string> = {
	retirement: "Old-Age Pension",
	reduced: "Reduced Earning Capacity Pension",
	survivor: "Survivor Pension",
};

export const OTHER_INCOME_TYPES: Record<string, string> = {
	sick_pay: "Health Insurance Benefits",
	alimony: "Alimony",
	other: "Rental and Leasing",
};

const EMPLOYMENT_INCOME_TYPES: Record<string, string> = {
	employed: "Employment",
	self_employed: "Other Self-Employment",
};

/** An amount the user typed per option, e.g. `{ retirement: "650" }`. */
export type IncomeAmounts = Record<string, string>;

const toMonthlyAmount = (amount: string | undefined) =>
	!amount || amount.trim() === "" ? null : parseAmount(amount);

const applicantRow = (entries: IncomeEntry[], incomeType: string) =>
	entries.find(
		(row) =>
			row.incomeType === incomeType && !Number.isInteger(row.personSortOrder),
	);

/**
 * The rows a page writes: every line it asks about, with the typed amount for
 * the chosen options and 0 for the others. A chosen option without an amount
 * is stored without one; a page answered with nothing writes nothing.
 */
export const incomeRows = (
	incomeTypes: Record<string, string>,
	chosen: string[],
	amounts: IncomeAmounts,
): IncomeEntry[] =>
	chosen.length === 0
		? []
		: Object.entries(incomeTypes).map(([option, incomeType]) => ({
				incomeType,
				monthlyAmount: chosen.includes(option)
					? toMonthlyAmount(amounts[option])
					: 0,
			}));

/** The options the stored rows answer: those with income, or "none" when every stored line is 0. */
export const storedIncomeOptions = (
	incomeTypes: Record<string, string>,
	entries: IncomeEntry[],
): string[] => {
	const stored = Object.entries(incomeTypes).flatMap(([option, incomeType]) => {
		const row = applicantRow(entries, incomeType);
		return row ? [{ option, hasIncome: row.monthlyAmount !== 0 }] : [];
	});
	if (stored.length === 0) {
		return [];
	}
	const withIncome = stored.filter((s) => s.hasIncome).map((s) => s.option);
	return withIncome.length > 0 ? withIncome : ["none"];
};

export const hasInvalidAmount = (chosen: string[], amounts: IncomeAmounts) =>
	chosen.some((option) => isInvalidAmount(amounts[option] ?? ""));

export const storedIncomeAmounts = (
	incomeTypes: Record<string, string>,
	entries: IncomeEntry[],
): IncomeAmounts =>
	Object.fromEntries(
		Object.entries(incomeTypes).flatMap(([option, incomeType]) => {
			const amount = applicantRow(entries, incomeType)?.monthlyAmount;
			return amount ? [[option, String(amount)]] : [];
		}),
	);

/** Employees and trainees earn on the employment line, the self-employed on their own. */
export const employmentRows = (
	employmentType: string,
	amount: string,
): IncomeEntry[] => {
	if (employmentType === "") {
		return [];
	}
	const option =
		employmentType === "self_employed" ? "self_employed" : "employed";
	const chosen = isWithoutEmployment(employmentType) ? ["none"] : [option];
	return incomeRows(EMPLOYMENT_INCOME_TYPES, chosen, { [option]: amount });
};

/** The stored employment income: the self-employed line if it has any, else the employment line. */
export const storedEmploymentIncome = (
	entries: IncomeEntry[],
): { isSelfEmployed: boolean; amount: string } => {
	const amounts = storedIncomeAmounts(EMPLOYMENT_INCOME_TYPES, entries);
	const isSelfEmployed = storedIncomeOptions(
		EMPLOYMENT_INCOME_TYPES,
		entries,
	).includes("self_employed");
	return {
		isSelfEmployed,
		amount: amounts[isSelfEmployed ? "self_employed" : "employed"] ?? "",
	};
};

/** Country, check digits and account, as the validation engine checks them: a German IBAN has 22 characters.
 * The check digits aren't verified, so a made-up IBAN passes too. */
export const isValidIban = (iban: string) =>
	iban.startsWith("DE")
		? /^DE\d{20}$/.test(iban)
		: /^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(iban);
