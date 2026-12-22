import { describe, expect, it } from "vitest";
import { AppRoutes } from "../constants/routes";
import {
	askedBySectionPage,
	formPart,
	visitKey,
	formSectionRoute,
	nextPageInSection,
	nextWizardTarget,
	type WizardState,
} from "./wizard";

const state = (missing_fields: string[]): WizardState => ({
	is_complete: missing_fields.length === 0,
	section: null,
	fields: [],
	missing_fields,
});

const ABOUT_ME = { route: AppRoutes.ApplicationAboutMeQuestions, lastPage: 6 };

describe("nextPageInSection", () => {
	it("goes to the first page from the fallback on that has an open field", () => {
		const open = state([
			"personal_details -> applicant -> first_name",
			"personal_details -> applicant -> citizenship -> is_german_citizen",
		]);

		expect(nextPageInSection(open, 2, ABOUT_ME)).toBe(6);
	});

	it("shows a page the form knows nothing of only when the flow picks it", () => {
		const open = state(["personal_details -> applicant -> nationality"]);

		expect(nextPageInSection(open, 5, ABOUT_ME)).toBe(5);
		expect(nextPageInSection(state([]), 4, ABOUT_ME)).toBeNull();
	});

	it("leaves the choice to the section without the form logic", () => {
		expect(nextPageInSection(null, 3, ABOUT_ME)).toBe(3);
	});
});

describe("nextWizardTarget", () => {
	it("follows the form order to the page that asks the next open field", () => {
		const open = state([
			"personal_details -> applicant -> birth_name",
			"personal_details -> applicant -> has_guardian",
		]);

		expect(nextWizardTarget(open, [])).toEqual({
			route: formSectionRoute("personal_details"),
		});
		expect(
			nextWizardTarget(open, [
				visitKey(formPart("personal_details"), open.missing_fields),
			]),
		).toEqual({ route: AppRoutes.ApplicationHouseholdQuestions, page: 1 });
	});

	it("falls back to the form section once its page was visited, and asks the partner there", () => {
		expect(
			nextWizardTarget(state(["bank_details -> iban"]), [
				visitKey(AppRoutes.ApplicationIncomeAssetsQuestions, [
					"bank_details -> iban",
				]),
			]),
		).toEqual({ route: formSectionRoute("bank_details") });
		expect(
			nextWizardTarget(
				state(["personal_details -> partner -> first_name"]),
				[],
			),
		).toEqual({ route: formSectionRoute("personal_details") });
	});

	it("starts a section wizard at its first open page", () => {
		const open = state([
			"work_capacity -> applicant -> disability -> has_disability_id",
			"work_capacity -> applicant -> care -> is_care_dependent",
		]);

		expect(nextWizardTarget(open, [])).toEqual({
			route: AppRoutes.ApplicationHealthQuestions,
			page: 1,
		});
	});

	it("ends once every open part was visited", () => {
		const open = state(["assets -> has_securities"]);

		expect(
			nextWizardTarget(open, [
				visitKey(formPart("assets"), open.missing_fields),
			]),
		).toBeNull();
	});

	it("visits a section wizard again once other of its fields open", () => {
		const left = visitKey(AppRoutes.ApplicationIncomeAssetsQuestions, []);

		expect(
			nextWizardTarget(state(["income -> applicant -> income"]), [left]),
		).toEqual({ route: AppRoutes.ApplicationIncomeAssetsQuestions, page: 3 });
	});

	it("leaves fields printed on the ID card to its upload", () => {
		const path =
			"personal_details -> applicant -> id_document_issuing_authority";

		expect(nextWizardTarget(state([path]), [])).toBeNull();
		expect(askedBySectionPage(path, [])).toBe(false);
	});

	it("visits a form section again once other fields open in it", () => {
		const visited = visitKey(formPart("personal_details"), [
			"personal_details -> applicant -> birth_name",
		]);

		expect(
			nextWizardTarget(
				state([
					"personal_details -> applicant -> birth_name",
					"personal_details -> partner -> first_name",
				]),
				[visited],
			),
		).toEqual({ route: formSectionRoute("personal_details") });
	});
});

describe("askedBySectionPage", () => {
	it("leaves a field to its section wizard until that was visited", () => {
		const path = "personal_details -> applicant -> has_guardian";

		expect(askedBySectionPage(path, [])).toBe(false);
		expect(
			askedBySectionPage(path, [
				visitKey(AppRoutes.ApplicationHouseholdQuestions, [path]),
			]),
		).toBe(true);
		expect(askedBySectionPage("assets -> has_securities", [])).toBe(true);
	});
});
