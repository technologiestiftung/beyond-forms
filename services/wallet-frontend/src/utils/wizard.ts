import type { NavigateFunction } from "react-router-dom";
import { env } from "../config/env.config";
import { AppRoutes } from "../constants/routes";
import { authenticatedFetch } from "./apiClient";
import type { ChatCardValue } from "../schemas/chatCard.schema";

/** How to ask an open field; the backend derives it from the field's column. */
export interface WizardInput {
	key: string;
	kind: "choice" | "select" | "amount" | "number" | "date" | "text";
	options?: ChatCardValue[];
	options_source?: "countries";
	optional?: boolean;
}

export interface WizardField {
	path: string;
	field: string;
	person: "applicant" | "partner";
	/** null for a money row, which the section pages ask. */
	input: WizardInput | null;
}

/** The backend's view of the form: the open fields of one section, and all open fields in form order. */
export interface WizardState {
	is_complete: boolean;
	section: string | null;
	fields: WizardField[];
	missing_fields: string[];
}

/** What the wizard passes along in the location state: the page to open, and the parts already visited. */
export interface WizardLocationState {
	page?: number;
	wizardDone?: string[];
}

type PageRef = { route: string; page: number };

const page = (route: string, pageNumber: number, fields: string[]) =>
	fields.map((field) => [field, { route, page: pageNumber }] as const);

/** The page of the section wizards that asks each form field of the applicant. */
export const FIELD_PAGES: Record<string, PageRef> = Object.fromEntries([
	...page(AppRoutes.ApplicationAboutMeQuestions, 1, [
		"first_name",
		"last_name",
	]),
	...page(AppRoutes.ApplicationAboutMeQuestions, 2, [
		"date_of_birth",
		"place_of_birth",
	]),
	...page(AppRoutes.ApplicationAboutMeQuestions, 3, ["legal_gender"]),
	...page(AppRoutes.ApplicationAboutMeQuestions, 4, [
		"street",
		"house_number",
		"zip_code",
		"city",
	]),
	...page(AppRoutes.ApplicationAboutMeQuestions, 6, [
		"is_german_citizen",
		"nationality",
	]),
	...page(AppRoutes.ApplicationHouseholdQuestions, 1, [
		"has_custodian",
		"has_guardian",
	]),
	...page(AppRoutes.ApplicationHouseholdQuestions, 2, [
		"displaced_status",
		"displaced_issued_on",
		"displaced_issued_by",
	]),
	...page(AppRoutes.ApplicationHouseholdQuestions, 3, [
		"social_security_type",
		"health_insurance_status",
	]),
	...page(AppRoutes.ApplicationHouseholdQuestions, 4, [
		"persons_in_household_count",
	]),
	...page(AppRoutes.ApplicationHouseholdQuestions, 5, [
		"marital_status",
		"married_since",
	]),
	...page(AppRoutes.ApplicationHousingQuestions, 2, ["accomodation_type"]),
	...page(AppRoutes.ApplicationHousingQuestions, 3, [
		"tenancy_status",
		"landlord_name",
		"free_housing_right_holder",
	]),
	...page(AppRoutes.ApplicationHousingQuestions, 4, [
		"sublet_room_count",
		"sublet_rent_income",
	]),
	...page(AppRoutes.ApplicationHousingQuestions, 5, ["rent_paid_until"]),
	...page(AppRoutes.ApplicationHousingQuestions, 6, [
		"rent_total",
		"heating_costs",
		"hot_water_costs",
		"cable_tv_costs",
	]),
	...page(AppRoutes.ApplicationHousingQuestions, 7, [
		"living_area",
		"number_of_rooms",
	]),
	...page(AppRoutes.ApplicationHousingQuestions, 8, ["heating_type"]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 1, [
		"has_applied_for_benefits_awaiting_decision",
		"event_date",
		"benefit_type",
		"office_reference",
	]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 2, [
		"has_received_previous_benefits",
		"previous_benefits_end_date",
		"previous_benefits_authority",
		"previous_benefits_ref_no",
	]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 3, ["income"]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 4, [
		"is_currently_employed",
		"work_scope_and_type",
		"employer_name",
	]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 6, [
		"are_one_time_payments_expected",
		"amount",
	]),
	...page(AppRoutes.ApplicationIncomeAssetsQuestions, 7, [
		"bank_name",
		"account_holder",
		"iban",
	]),
	...page(AppRoutes.ApplicationHealthQuestions, 1, ["is_care_dependent"]),
	...page(AppRoutes.ApplicationHealthQuestions, 2, [
		"has_inpatient_facility_accommodation",
	]),
	...page(AppRoutes.ApplicationHealthQuestions, 3, [
		"inpatient_facility_move_in_date",
		"inpatient_facility_last_residence",
	]),
	...page(AppRoutes.ApplicationHealthQuestions, 6, ["has_disability_id"]),
	...page(AppRoutes.ApplicationHealthQuestions, 7, [
		"disability_valid_until",
		"merkzeichen",
	]),
	...page(AppRoutes.ApplicationHealthQuestions, 8, [
		"has_costly_medical_nutrition",
	]),
]);

const parts = (path: string) => path.split(" -> ");

/** Fields printed on a document, which its upload fills in: few people know them, so the wizard never asks. */
const DOCUMENT_FIELDS = new Set([
	"id_document_issuing_authority",
	"id_document_valid_until",
]);

const fromDocument = (path: string) =>
	DOCUMENT_FIELDS.has(parts(path)[parts(path).length - 1]);

/** The page that asks an open field, if one does; the partner's fields only the form sections ask. */
const pageOf = (path: string): PageRef | undefined => {
	const fieldParts = parts(path);
	return fieldParts.includes("partner")
		? undefined
		: FIELD_PAGES[fieldParts[fieldParts.length - 1]];
};

export const formSectionRoute = (section: string) =>
	AppRoutes.ApplicationFormSection.replace(":section", section);

/** A part of the wizard: a section wizard's route, or this for a form section's page. */
export const formPart = (section: string) => `form:${section}`;

const openIn = (part: string, missingFields: string[]) =>
	missingFields.filter((path) =>
		part.startsWith("form:")
			? formPart(parts(path)[0]) === part
			: pageOf(path)?.route === part,
	);

/**
 * A visited part, with the fields open in it when it was left. It is visited again once others open in it,
 * like the income after "no income: no", or the partner's after the partner was added; unchanged, it is
 * not, so nothing loops.
 */
export const visitKey = (part: string, missingFields: string[]) =>
	`${part}|${openIn(part, missingFields).join(",")}`;

const visited = (part: string, done: string[]) =>
	done.some((key) => key.startsWith(`${part}|`));

/**
 * The next page of a section wizard: from `fallback`, the page its own flow would show next, the first
 * page with an open field. null when the rest of the section is answered. Without an evaluation, as with
 * the mock backend, the section's own flow decides.
 */
export const nextPageInSection = (
	state: WizardState | null | undefined,
	fallback: number,
	{ route, lastPage }: { route: string; lastPage: number },
): number | null => {
	if (!state) {
		return fallback;
	}
	const sectionPages = Object.values(FIELD_PAGES).filter(
		(ref) => ref.route === route,
	);
	const open = new Set(
		state.missing_fields
			.map(pageOf)
			.filter((ref) => ref?.route === route)
			.map((ref) => ref?.page),
	);
	for (let candidate = fallback; candidate <= lastPage; candidate++) {
		const asksFormFields = sectionPages.some((ref) => ref.page === candidate);
		// a page the form knows nothing of is shown when the section's own flow picks it
		if (open.has(candidate) || (candidate === fallback && !asksFormFields)) {
			return candidate;
		}
	}
	return null;
};

/** Whether a form section's open field is left to the generic section page. */
export const askedBySectionPage = (path: string, done: string[]) => {
	const ref = pageOf(path);
	return !fromDocument(path) && (!ref || visited(ref.route, done));
};

/**
 * Where the wizard goes next: the first open field in form order, in the section wizard that asks it, from
 * that section's first open page, or on its form section's page.
 */
export const nextWizardTarget = (
	state: WizardState,
	done: string[],
): { route: string; page?: number } | null => {
	for (const path of state.missing_fields.filter(
		(open) => !fromDocument(open),
	)) {
		const ref = pageOf(path);
		if (ref && !done.includes(visitKey(ref.route, state.missing_fields))) {
			// a section starts at its first open page, so its own flow can branch from there
			const pages = state.missing_fields
				.map(pageOf)
				.filter((other) => other?.route === ref.route)
				.map((other) => other?.page ?? ref.page);
			return { route: ref.route, page: Math.min(...pages) };
		}
		const section = parts(path)[0];
		if (!done.includes(visitKey(formPart(section), state.missing_fields))) {
			return { route: formSectionRoute(section) };
		}
	}
	return null;
};

export const fetchWizardState = async (
	section?: string,
): Promise<WizardState> => {
	const query = section ? `?section=${encodeURIComponent(section)}` : "";
	const response = await authenticatedFetch(
		`${env.VITE_API_URL}/application/wizard${query}`,
	);
	if (!response.ok) {
		throw new Error(`Wizard state unavailable: ${response.status}`);
	}
	return response.json();
};

/** Saves answers to open fields; the error messages if the backend rejected them. */
export const answerWizard = async (
	fields: string[],
	person: WizardField["person"],
	values: Record<string, ChatCardValue>,
): Promise<string[]> => {
	const response = await authenticatedFetch(
		`${env.VITE_API_URL}/application/wizard/answer`,
		{
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({
				fields,
				person: person === "partner" ? "partner" : null,
				values,
			}),
		},
	);
	if (response.ok) {
		return [];
	}
	const body = await response.json().catch(() => ({}));
	const detail = body?.detail;
	return Array.isArray(detail) ? detail.map(String) : [String(detail ?? "")];
};

/** Leaves a part of the wizard for the next open one, or the overview when nothing is left. */
export const continueWizard = async (
	navigate: NavigateFunction,
	done: string[],
	current?: string,
) => {
	// the mock backend has no form logic, so its wizard ends with each section
	if (env.VITE_USE_MOCKS || env.VITE_USE_MOCK_AUTH) {
		navigate(AppRoutes.ApplicationOverview);
		return;
	}
	try {
		const state = await fetchWizardState();
		const left = current
			? [...done, visitKey(current, state.missing_fields)]
			: done;
		const target = nextWizardTarget(state, left);
		if (target) {
			navigate(target.route, {
				state: { page: target.page, wizardDone: left },
			});
			return;
		}
	} catch {
		// the overview shows what is left
	}
	navigate(AppRoutes.ApplicationOverview);
};

export const wizardLocationState = (state: unknown): WizardLocationState =>
	state && typeof state === "object" ? (state as WizardLocationState) : {};
