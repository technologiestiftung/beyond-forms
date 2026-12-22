import type {
	Profile,
	ProfileUpdatePayload,
} from "../../schemas/profile.schema";
import type { WizardState } from "../../utils/wizard";

export interface ProfileResponse {
	success: boolean;
	message?: string;
	data?: {
		profile?: Profile;
		validation_status?: "draft" | "valid" | "unknown";
		rules_warnings?: Array<{ field_path: string; message: string }>;
		/** The form's open fields after the save; null while the form logic is unavailable. */
		wizard_evaluation?: WizardState | null;
	};
	validationErrors?: Array<{ field_path: string; message: string }>;
}

export interface IProfileService {
	/**
	 * Retrieves the full profile including all sections.
	 */
	getProfile(): Promise<Profile | null>;

	/**
	 * Updates a specific section of the profile.
	 * @param section The key of the section in ProfileSchema (e.g., 'personalData', 'financial')
	 * @param data The updated data for that section.
	 */
	updateProfileSection<K extends keyof Profile>(
		section: K,
		data: Partial<Profile[K]> & { validateEntireForm?: boolean },
	): Promise<ProfileResponse>;

	/**
	 * Submits the full profile data with full validation.
	 */
	submitProfile(data: ProfileUpdatePayload): Promise<ProfileResponse>;

	/**
	 * Deletes the user profile and all linked records/files on the server.
	 */
	deleteProfile(): Promise<void>;
}
