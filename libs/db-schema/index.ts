
export type Json = string | number | boolean | null | { [key: string]: Json | undefined } | Json[]

export type Database = {
  
  "public": {
          Tables: {
            "alembic_version": {
                  Row: {
                    "version_num": string
                  }
                  ComputedFields: never
                  Insert: {
                    "version_num": string
                  }
                  Update: {
                    "version_num"?: string
                  }
                  Relationships: [
                    
                  ]
                },"asset_entries": {
                  Row: {
                    "amount": number | null,"asset_type": Database["public"]['Enums']["asset_type"],"created_at": string,"description": string | null,"id": string,"person_id": string | null,"updated_at": string,"user_id": string
                  }
                  ComputedFields: never
                  Insert: {
                    "amount"?: number | null,"asset_type": Database["public"]['Enums']["asset_type"],"created_at"?: string,"description"?: string | null,"id"?: string,"person_id"?: string | null,"updated_at"?: string,"user_id": string
                  }
                  Update: {
                    "amount"?: number | null,"asset_type"?: Database["public"]['Enums']["asset_type"],"created_at"?: string,"description"?: string | null,"id"?: string,"person_id"?: string | null,"updated_at"?: string,"user_id"?: string
                  }
                  Relationships: [
                    {
      foreignKeyName: "asset_entries_person_id_fkey"
      columns: ["person_id"]
isOneToOne: false
      referencedRelation: "associated_persons"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "asset_entries_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"associated_persons": {
                  Row: {
                    "association_type": Database["public"]['Enums']["association_type"],"asylum_applied_on": string | null,"asylum_lawsuit_filed_on": string | null,"asylum_lawyer": string | null,"asylum_office": string | null,"asylum_rejected_on": string | null,"asylum_status": Database["public"]['Enums']["asylum_status_type"] | null,"birth_name": string | null,"can_work_at_least_3h_daily": boolean | null,"care_level": Database["public"]['Enums']["care_level_type"] | null,"commute_distance_km": number | null,"created_at": string,"date_of_birth": string | null,"declaration_of_commitment_period": string | null,"declaration_of_commitment_sponsor": string | null,"disability_application_pending": boolean | null,"disability_valid_until": string | null,"displaced_issued_by": string | null,"displaced_issued_on": string | null,"displaced_status": Database["public"]['Enums']["displaced_status_type"] | null,"education_or_study_subject": string | null,"employer_name": string | null,"employment_office_customer_number": string | null,"employment_permission": Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by": string | null,"employment_permission_valid_until": string | null,"employment_status": string | null,"first_name": string | null,"has_applied_for_asylum_benefits": boolean | null,"has_applied_for_sgb2_benefits": boolean | null,"has_child_with_substantial_income": boolean | null,"has_custodian": boolean | null,"has_declaration_of_commitment": boolean | null,"has_disability_id": boolean | null,"has_guardian": boolean | null,"has_inpatient_facility_accommodation": boolean | null,"has_no_income": boolean | null,"has_own_income": boolean | null,"has_permanent_reduction_in_earning_capacity": boolean | null,"has_received_previous_benefits": boolean | null,"have_parents_substantial_joint_income": boolean | null,"health_insurance_provider": string | null,"health_insurance_status": Database["public"]['Enums']["health_insurance_status_type"] | null,"id": string,"id_document_issuing_authority": string | null,"id_document_valid_until": string | null,"inpatient_facility_assigned_from": string | null,"inpatient_facility_assigned_until": string | null,"inpatient_facility_last_residence": string | null,"is_alimony_obligated": boolean | null,"is_care_dependent": boolean | null,"is_german_citizen": boolean | null,"is_student_or_trainee": boolean | null,"last_entry_date": string | null,"last_habitual_residence_abroad": string | null,"last_name": string | null,"legal_gender": Database["public"]['Enums']["gender_type"] | null,"lives_in_household": boolean,"marital_status": Database["public"]['Enums']["marital_status_type"] | null,"merkzeichen": Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total": number | null,"monthly_income": number | null,"monthly_pension_income": number | null,"nationality": string | null,"pension_insurance_no": string | null,"pension_insurance_provider": string | null,"place_of_birth": string | null,"previous_benefits_authority": string | null,"previous_benefits_end_date": string | null,"previous_benefits_ref_no": string | null,"previous_benefits_start_date": string | null,"previous_stays_in_germany": string | null,"reasons_for_stay": string | null,"reduced_work_capacity_end_date": string | null,"reduced_work_capacity_is_permanent": boolean | null,"reduced_work_capacity_reason": string | null,"reduced_work_capacity_start_date": string | null,"relationship_to_applicant": string | null,"residence_document_issued_by": string | null,"residence_document_kind": Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on": string | null,"residence_document_lawyer": string | null,"residence_document_valid_until": string | null,"second_nationality": string | null,"social_security_type": Database["public"]['Enums']["social_security_type_type"] | null,"sort_order": number,"travel_document_issued_by": string | null,"travel_document_issued_on": string | null,"travel_document_kind": Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number": string | null,"travel_document_valid_until": string | null,"updated_at": string,"user_id": string,"work_scope_and_type": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "association_type": Database["public"]['Enums']["association_type"],"asylum_applied_on"?: string | null,"asylum_lawsuit_filed_on"?: string | null,"asylum_lawyer"?: string | null,"asylum_office"?: string | null,"asylum_rejected_on"?: string | null,"asylum_status"?: Database["public"]['Enums']["asylum_status_type"] | null,"birth_name"?: string | null,"can_work_at_least_3h_daily"?: boolean | null,"care_level"?: Database["public"]['Enums']["care_level_type"] | null,"commute_distance_km"?: number | null,"created_at"?: string,"date_of_birth"?: string | null,"declaration_of_commitment_period"?: string | null,"declaration_of_commitment_sponsor"?: string | null,"disability_application_pending"?: boolean | null,"disability_valid_until"?: string | null,"displaced_issued_by"?: string | null,"displaced_issued_on"?: string | null,"displaced_status"?: Database["public"]['Enums']["displaced_status_type"] | null,"education_or_study_subject"?: string | null,"employer_name"?: string | null,"employment_office_customer_number"?: string | null,"employment_permission"?: Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by"?: string | null,"employment_permission_valid_until"?: string | null,"employment_status"?: string | null,"first_name"?: string | null,"has_applied_for_asylum_benefits"?: boolean | null,"has_applied_for_sgb2_benefits"?: boolean | null,"has_child_with_substantial_income"?: boolean | null,"has_custodian"?: boolean | null,"has_declaration_of_commitment"?: boolean | null,"has_disability_id"?: boolean | null,"has_guardian"?: boolean | null,"has_inpatient_facility_accommodation"?: boolean | null,"has_no_income"?: boolean | null,"has_own_income"?: boolean | null,"has_permanent_reduction_in_earning_capacity"?: boolean | null,"has_received_previous_benefits"?: boolean | null,"have_parents_substantial_joint_income"?: boolean | null,"health_insurance_provider"?: string | null,"health_insurance_status"?: Database["public"]['Enums']["health_insurance_status_type"] | null,"id"?: string,"id_document_issuing_authority"?: string | null,"id_document_valid_until"?: string | null,"inpatient_facility_assigned_from"?: string | null,"inpatient_facility_assigned_until"?: string | null,"inpatient_facility_last_residence"?: string | null,"is_alimony_obligated"?: boolean | null,"is_care_dependent"?: boolean | null,"is_german_citizen"?: boolean | null,"is_student_or_trainee"?: boolean | null,"last_entry_date"?: string | null,"last_habitual_residence_abroad"?: string | null,"last_name"?: string | null,"legal_gender"?: Database["public"]['Enums']["gender_type"] | null,"lives_in_household"?: boolean,"marital_status"?: Database["public"]['Enums']["marital_status_type"] | null,"merkzeichen"?: Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total"?: number | null,"monthly_income"?: number | null,"monthly_pension_income"?: number | null,"nationality"?: string | null,"pension_insurance_no"?: string | null,"pension_insurance_provider"?: string | null,"place_of_birth"?: string | null,"previous_benefits_authority"?: string | null,"previous_benefits_end_date"?: string | null,"previous_benefits_ref_no"?: string | null,"previous_benefits_start_date"?: string | null,"previous_stays_in_germany"?: string | null,"reasons_for_stay"?: string | null,"reduced_work_capacity_end_date"?: string | null,"reduced_work_capacity_is_permanent"?: boolean | null,"reduced_work_capacity_reason"?: string | null,"reduced_work_capacity_start_date"?: string | null,"relationship_to_applicant"?: string | null,"residence_document_issued_by"?: string | null,"residence_document_kind"?: Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on"?: string | null,"residence_document_lawyer"?: string | null,"residence_document_valid_until"?: string | null,"second_nationality"?: string | null,"social_security_type"?: Database["public"]['Enums']["social_security_type_type"] | null,"sort_order"?: number,"travel_document_issued_by"?: string | null,"travel_document_issued_on"?: string | null,"travel_document_kind"?: Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number"?: string | null,"travel_document_valid_until"?: string | null,"updated_at"?: string,"user_id": string,"work_scope_and_type"?: string | null
                  }
                  Update: {
                    "association_type"?: Database["public"]['Enums']["association_type"],"asylum_applied_on"?: string | null,"asylum_lawsuit_filed_on"?: string | null,"asylum_lawyer"?: string | null,"asylum_office"?: string | null,"asylum_rejected_on"?: string | null,"asylum_status"?: Database["public"]['Enums']["asylum_status_type"] | null,"birth_name"?: string | null,"can_work_at_least_3h_daily"?: boolean | null,"care_level"?: Database["public"]['Enums']["care_level_type"] | null,"commute_distance_km"?: number | null,"created_at"?: string,"date_of_birth"?: string | null,"declaration_of_commitment_period"?: string | null,"declaration_of_commitment_sponsor"?: string | null,"disability_application_pending"?: boolean | null,"disability_valid_until"?: string | null,"displaced_issued_by"?: string | null,"displaced_issued_on"?: string | null,"displaced_status"?: Database["public"]['Enums']["displaced_status_type"] | null,"education_or_study_subject"?: string | null,"employer_name"?: string | null,"employment_office_customer_number"?: string | null,"employment_permission"?: Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by"?: string | null,"employment_permission_valid_until"?: string | null,"employment_status"?: string | null,"first_name"?: string | null,"has_applied_for_asylum_benefits"?: boolean | null,"has_applied_for_sgb2_benefits"?: boolean | null,"has_child_with_substantial_income"?: boolean | null,"has_custodian"?: boolean | null,"has_declaration_of_commitment"?: boolean | null,"has_disability_id"?: boolean | null,"has_guardian"?: boolean | null,"has_inpatient_facility_accommodation"?: boolean | null,"has_no_income"?: boolean | null,"has_own_income"?: boolean | null,"has_permanent_reduction_in_earning_capacity"?: boolean | null,"has_received_previous_benefits"?: boolean | null,"have_parents_substantial_joint_income"?: boolean | null,"health_insurance_provider"?: string | null,"health_insurance_status"?: Database["public"]['Enums']["health_insurance_status_type"] | null,"id"?: string,"id_document_issuing_authority"?: string | null,"id_document_valid_until"?: string | null,"inpatient_facility_assigned_from"?: string | null,"inpatient_facility_assigned_until"?: string | null,"inpatient_facility_last_residence"?: string | null,"is_alimony_obligated"?: boolean | null,"is_care_dependent"?: boolean | null,"is_german_citizen"?: boolean | null,"is_student_or_trainee"?: boolean | null,"last_entry_date"?: string | null,"last_habitual_residence_abroad"?: string | null,"last_name"?: string | null,"legal_gender"?: Database["public"]['Enums']["gender_type"] | null,"lives_in_household"?: boolean,"marital_status"?: Database["public"]['Enums']["marital_status_type"] | null,"merkzeichen"?: Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total"?: number | null,"monthly_income"?: number | null,"monthly_pension_income"?: number | null,"nationality"?: string | null,"pension_insurance_no"?: string | null,"pension_insurance_provider"?: string | null,"place_of_birth"?: string | null,"previous_benefits_authority"?: string | null,"previous_benefits_end_date"?: string | null,"previous_benefits_ref_no"?: string | null,"previous_benefits_start_date"?: string | null,"previous_stays_in_germany"?: string | null,"reasons_for_stay"?: string | null,"reduced_work_capacity_end_date"?: string | null,"reduced_work_capacity_is_permanent"?: boolean | null,"reduced_work_capacity_reason"?: string | null,"reduced_work_capacity_start_date"?: string | null,"relationship_to_applicant"?: string | null,"residence_document_issued_by"?: string | null,"residence_document_kind"?: Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on"?: string | null,"residence_document_lawyer"?: string | null,"residence_document_valid_until"?: string | null,"second_nationality"?: string | null,"social_security_type"?: Database["public"]['Enums']["social_security_type_type"] | null,"sort_order"?: number,"travel_document_issued_by"?: string | null,"travel_document_issued_on"?: string | null,"travel_document_kind"?: Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number"?: string | null,"travel_document_valid_until"?: string | null,"updated_at"?: string,"user_id"?: string,"work_scope_and_type"?: string | null
                  }
                  Relationships: [
                    {
      foreignKeyName: "associated_persons_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"benefit_claim_entries": {
                  Row: {
                    "amount": number | null,"benefit_type": string | null,"claim_kind": Database["public"]['Enums']["benefit_claim_kind"],"created_at": string,"event_date": string | null,"id": string,"office_reference": string | null,"person_id": string | null,"sort_order": number,"updated_at": string,"user_id": string
                  }
                  ComputedFields: never
                  Insert: {
                    "amount"?: number | null,"benefit_type"?: string | null,"claim_kind": Database["public"]['Enums']["benefit_claim_kind"],"created_at"?: string,"event_date"?: string | null,"id"?: string,"office_reference"?: string | null,"person_id"?: string | null,"sort_order"?: number,"updated_at"?: string,"user_id": string
                  }
                  Update: {
                    "amount"?: number | null,"benefit_type"?: string | null,"claim_kind"?: Database["public"]['Enums']["benefit_claim_kind"],"created_at"?: string,"event_date"?: string | null,"id"?: string,"office_reference"?: string | null,"person_id"?: string | null,"sort_order"?: number,"updated_at"?: string,"user_id"?: string
                  }
                  Relationships: [
                    {
      foreignKeyName: "benefit_claim_entries_person_id_fkey"
      columns: ["person_id"]
isOneToOne: false
      referencedRelation: "associated_persons"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "benefit_claim_entries_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"berlin_addresses": {
                  Row: {
                    "bez_name": string,"hnr": string,"id": number,"plz": string,"street": string
                  }
                  ComputedFields: never
                  Insert: {
                    "bez_name": string,"hnr": string,"id"?: number,"plz": string,"street": string
                  }
                  Update: {
                    "bez_name"?: string,"hnr"?: string,"id"?: number,"plz"?: string,"street"?: string
                  }
                  Relationships: [
                    
                  ]
                },"cms_tutorials": {
                  Row: {
                    "content": NonNullable<Json>,"created_at": string | null,"id": string,"slug": string,"sort_order": number,"subtitle": NonNullable<Json>,"title": NonNullable<Json>,"updated_at": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "content"?: NonNullable<Json>,"created_at"?: string | null,"id"?: string,"slug": string,"sort_order"?: number,"subtitle"?: NonNullable<Json>,"title"?: NonNullable<Json>,"updated_at"?: string | null
                  }
                  Update: {
                    "content"?: NonNullable<Json>,"created_at"?: string | null,"id"?: string,"slug"?: string,"sort_order"?: number,"subtitle"?: NonNullable<Json>,"title"?: NonNullable<Json>,"updated_at"?: string | null
                  }
                  Relationships: [
                    
                  ]
                },"conversation_messages": {
                  Row: {
                    "content": string | null,"created_at": string | null,"fk_conversation_id": string,"id": string,"message_metadata": Json | null,"message_role": Database["public"]['Enums']["chat_message_role_type"],"updated_at": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "content"?: string | null,"created_at"?: string | null,"fk_conversation_id": string,"id"?: string,"message_metadata"?: Json | null,"message_role": Database["public"]['Enums']["chat_message_role_type"],"updated_at"?: string | null
                  }
                  Update: {
                    "content"?: string | null,"created_at"?: string | null,"fk_conversation_id"?: string,"id"?: string,"message_metadata"?: Json | null,"message_role"?: Database["public"]['Enums']["chat_message_role_type"],"updated_at"?: string | null
                  }
                  Relationships: [
                    {
      foreignKeyName: "conversation_messages_fk_conversation_id_fkey"
      columns: ["fk_conversation_id"]
isOneToOne: false
      referencedRelation: "conversations"
      referencedColumns: ["id"]
    }
                  ]
                },"conversations": {
                  Row: {
                    "application_type": string | null,"created_at": string | null,"fk_user_id": string,"id": string,"status": Database["public"]['Enums']["conversation_status_type"],"updated_at": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "application_type"?: string | null,"created_at"?: string | null,"fk_user_id": string,"id"?: string,"status"?: Database["public"]['Enums']["conversation_status_type"],"updated_at"?: string | null
                  }
                  Update: {
                    "application_type"?: string | null,"created_at"?: string | null,"fk_user_id"?: string,"id"?: string,"status"?: Database["public"]['Enums']["conversation_status_type"],"updated_at"?: string | null
                  }
                  Relationships: [
                    {
      foreignKeyName: "conversations_fk_user_id_fkey"
      columns: ["fk_user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"expense_entries": {
                  Row: {
                    "created_at": string,"expense_type": Database["public"]['Enums']["expense_type"],"id": string,"monthly_amount": number | null,"note": string | null,"person_id": string | null,"updated_at": string,"user_id": string
                  }
                  ComputedFields: never
                  Insert: {
                    "created_at"?: string,"expense_type": Database["public"]['Enums']["expense_type"],"id"?: string,"monthly_amount"?: number | null,"note"?: string | null,"person_id"?: string | null,"updated_at"?: string,"user_id": string
                  }
                  Update: {
                    "created_at"?: string,"expense_type"?: Database["public"]['Enums']["expense_type"],"id"?: string,"monthly_amount"?: number | null,"note"?: string | null,"person_id"?: string | null,"updated_at"?: string,"user_id"?: string
                  }
                  Relationships: [
                    {
      foreignKeyName: "expense_entries_person_id_fkey"
      columns: ["person_id"]
isOneToOne: false
      referencedRelation: "associated_persons"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "expense_entries_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"income_entries": {
                  Row: {
                    "awarding_office": string | null,"created_at": string,"id": string,"income_type": Database["public"]['Enums']["income_type"],"monthly_amount": number | null,"person_id": string | null,"reference_no": string | null,"updated_at": string,"user_id": string
                  }
                  ComputedFields: never
                  Insert: {
                    "awarding_office"?: string | null,"created_at"?: string,"id"?: string,"income_type": Database["public"]['Enums']["income_type"],"monthly_amount"?: number | null,"person_id"?: string | null,"reference_no"?: string | null,"updated_at"?: string,"user_id": string
                  }
                  Update: {
                    "awarding_office"?: string | null,"created_at"?: string,"id"?: string,"income_type"?: Database["public"]['Enums']["income_type"],"monthly_amount"?: number | null,"person_id"?: string | null,"reference_no"?: string | null,"updated_at"?: string,"user_id"?: string
                  }
                  Relationships: [
                    {
      foreignKeyName: "income_entries_person_id_fkey"
      columns: ["person_id"]
isOneToOne: false
      referencedRelation: "associated_persons"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "income_entries_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"uploaded_files": {
                  Row: {
                    "bucket_name": string,"created_at": string | null,"id": string,"name": string,"object_name": string,"updated_at": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "bucket_name": string,"created_at"?: string | null,"id"?: string,"name": string,"object_name": string,"updated_at"?: string | null
                  }
                  Update: {
                    "bucket_name"?: string,"created_at"?: string | null,"id"?: string,"name"?: string,"object_name"?: string,"updated_at"?: string | null
                  }
                  Relationships: [
                    
                  ]
                },"user_applications": {
                  Row: {
                    "application_id": string,"created_at": string | null,"fk_user_id": string,"form_data": Json | null,"form_type": string,"last_reminded_at": string | null,"status": Database["public"]['Enums']["status_type"] | null,"updated_at": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "application_id": string,"created_at"?: string | null,"fk_user_id": string,"form_data"?: Json | null,"form_type": string,"last_reminded_at"?: string | null,"status"?: Database["public"]['Enums']["status_type"] | null,"updated_at"?: string | null
                  }
                  Update: {
                    "application_id"?: string,"created_at"?: string | null,"fk_user_id"?: string,"form_data"?: Json | null,"form_type"?: string,"last_reminded_at"?: string | null,"status"?: Database["public"]['Enums']["status_type"] | null,"updated_at"?: string | null
                  }
                  Relationships: [
                    {
      foreignKeyName: "user_applications_fk_user_id_fkey"
      columns: ["fk_user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"user_documents": {
                  Row: {
                    "confidence_score": number | null,"created_at": string | null,"document_id": string,"document_type": string,"fk_application_id": string,"fk_file_id": string | null,"fk_user_id": string,"internal_error_log": string | null,"raw_data": Json | null,"status": Database["public"]['Enums']["document_status_type"],"updated_at": string | null,"user_error_code": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "confidence_score"?: number | null,"created_at"?: string | null,"document_id"?: string,"document_type": string,"fk_application_id": string,"fk_file_id"?: string | null,"fk_user_id": string,"internal_error_log"?: string | null,"raw_data"?: Json | null,"status"?: Database["public"]['Enums']["document_status_type"],"updated_at"?: string | null,"user_error_code"?: string | null
                  }
                  Update: {
                    "confidence_score"?: number | null,"created_at"?: string | null,"document_id"?: string,"document_type"?: string,"fk_application_id"?: string,"fk_file_id"?: string | null,"fk_user_id"?: string,"internal_error_log"?: string | null,"raw_data"?: Json | null,"status"?: Database["public"]['Enums']["document_status_type"],"updated_at"?: string | null,"user_error_code"?: string | null
                  }
                  Relationships: [
                    {
      foreignKeyName: "user_documents_fk_application_id_fkey"
      columns: ["fk_application_id"]
isOneToOne: false
      referencedRelation: "user_applications"
      referencedColumns: ["application_id"]
    },{
      foreignKeyName: "user_documents_fk_file_id_fkey"
      columns: ["fk_file_id"]
isOneToOne: false
      referencedRelation: "uploaded_files"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "user_documents_fk_user_id_fkey"
      columns: ["fk_user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"user_tutorial_states": {
                  Row: {
                    "current_step": string | null,"status": Database["public"]['Enums']["tutorial_status_type"],"tutorial_id": string,"updated_at": string | null,"user_id": string
                  }
                  ComputedFields: never
                  Insert: {
                    "current_step"?: string | null,"status"?: Database["public"]['Enums']["tutorial_status_type"],"tutorial_id": string,"updated_at"?: string | null,"user_id": string
                  }
                  Update: {
                    "current_step"?: string | null,"status"?: Database["public"]['Enums']["tutorial_status_type"],"tutorial_id"?: string,"updated_at"?: string | null,"user_id"?: string
                  }
                  Relationships: [
                    {
      foreignKeyName: "user_tutorial_states_tutorial_id_fkey"
      columns: ["tutorial_id"]
isOneToOne: false
      referencedRelation: "cms_tutorials"
      referencedColumns: ["id"]
    },{
      foreignKeyName: "user_tutorial_states_user_id_fkey"
      columns: ["user_id"]
isOneToOne: false
      referencedRelation: "users"
      referencedColumns: ["id"]
    }
                  ]
                },"users": {
                  Row: {
                    "ability_to_work": Database["public"]['Enums']["ability_to_work_type"] | null,"accomodation_type": Database["public"]['Enums']["accomodation_type"] | null,"account_holder": string | null,"apartment_floor_location": string | null,"are_one_time_payments_expected": boolean | null,"assets_description": string | null,"assets_exceed_wohngeld_threshold": boolean | null,"asylum_applied_on": string | null,"asylum_lawsuit_filed_on": string | null,"asylum_lawyer": string | null,"asylum_office": string | null,"asylum_rejected_on": string | null,"asylum_status": Database["public"]['Enums']["asylum_status_type"] | null,"attends_school": boolean | null,"authentik_id": string | null,"azr_number": string | null,"bank_name": string | null,"benefits_awaiting_decision_application_date": string | null,"benefits_awaiting_decision_office": string | null,"benefits_awaiting_decision_reference": string | null,"benefits_awaiting_decision_type": string | null,"bic": string | null,"birth_name": string | null,"cable_tv_costs": number | null,"can_work_at_least_3h_daily": boolean | null,"care_level": Database["public"]['Enums']["care_level_type"] | null,"cared_for_relatives_last_5_years": boolean | null,"city": string | null,"claims_pregnancy_additional_need": boolean | null,"commercially_used_area_sqm": number | null,"commute_distance_km": number | null,"consents_to_bank_statement_retention": boolean | null,"consents_to_registry_verification": boolean | null,"costly_nutrition_person_names": string | null,"created_at": string,"date_of_birth": string | null,"declaration_of_commitment_period": string | null,"declaration_of_commitment_sponsor": string | null,"demo_seed_fixture_hash": string | null,"did_military_or_voluntary_service_last_5_years": boolean | null,"disability_application_pending": boolean | null,"disability_valid_until": string | null,"displaced_issued_by": string | null,"displaced_issued_on": string | null,"displaced_status": Database["public"]['Enums']["displaced_status_type"] | null,"district": string | null,"divorce_before_1977_fault": string | null,"divorce_case_number": string | null,"divorce_court": string | null,"divorce_date": string | null,"education_or_study_subject": string | null,"email": string | null,"employer_name": string | null,"employment_office_customer_number": string | null,"employment_permission": Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by": string | null,"employment_permission_valid_until": string | null,"expecting_mother_due_date": string | null,"expecting_mother_first_name": string | null,"expecting_mother_last_name": string | null,"expects_future_income_change": boolean | null,"expects_rent_change": boolean | null,"father_address": string | null,"father_employer": string | null,"father_name": string | null,"father_occupation": string | null,"fcm_token": string | null,"first_name": string | null,"former_spouse_address": string | null,"former_spouse_date_of_birth": string | null,"former_spouse_date_of_death": string | null,"former_spouse_name": string | null,"former_spouse_no_pension_contributions_reason": string | null,"former_spouse_paid_pension_contributions": boolean | null,"former_spouse_pension_insurer": string | null,"free_housing_right_holder": string | null,"furnished_sublet_rent_income": number | null,"furnished_sublet_room_count": number | null,"further_gifted_assets": boolean | null,"garage_costs": number | null,"gave_away_assets_last_10_years": boolean | null,"gross_negligence_last_10_years": boolean | null,"had_rent_debts_before": boolean | null,"has_applied_for_asylum_benefits": boolean | null,"has_applied_for_benefits_awaiting_decision": boolean | null,"has_applied_for_sgb2_benefits": boolean | null,"has_assets": boolean | null,"has_child_with_substantial_income": boolean | null,"has_childcare_expenses": boolean | null,"has_costly_medical_nutrition": boolean | null,"has_custodian": boolean | null,"has_declaration_of_commitment": boolean | null,"has_disability_id": boolean | null,"has_garage_costs": boolean | null,"has_guardian": boolean | null,"has_household_energy_costs": boolean | null,"has_inpatient_facility_accommodation": boolean | null,"has_maintenance_proceedings": boolean | null,"has_motor_vehicle": boolean | null,"has_no_income": boolean | null,"has_other_assets": boolean | null,"has_other_residence": boolean | null,"has_other_termination_reasons": boolean | null,"has_permanent_reduction_in_earning_capacity": boolean | null,"has_private_maintenance_agreement": boolean | null,"has_real_estate": boolean | null,"has_received_previous_benefits": boolean | null,"has_savings_and_cash": boolean | null,"has_secondary_residence": boolean | null,"has_securities": boolean | null,"has_subsidised_private_pension": boolean | null,"has_transfer_contract_claims": boolean | null,"has_unavoidable_special_need": boolean | null,"has_utility_arrears": boolean | null,"has_valuables": boolean | null,"has_waived_maintenance": boolean | null,"have_parents_substantial_joint_income": boolean | null,"health_insurance_provider": string | null,"health_insurance_status": Database["public"]['Enums']["health_insurance_status_type"] | null,"heating_costs": number | null,"heating_type": string | null,"hot_water_costs": number | null,"house_number": string | null,"household_energy_costs": number | null,"household_member_died_recently": boolean | null,"household_size_will_change": boolean | null,"iban": string | null,"id": string,"id_document_issuing_authority": string | null,"id_document_valid_until": string | null,"identification_numbers": string | null,"inpatient_facility_assigned_until": string | null,"inpatient_facility_last_residence": string | null,"inpatient_facility_move_in_date": string | null,"is_care_dependent": boolean | null,"is_currently_employed": boolean | null,"is_german_citizen": boolean | null,"is_living_area_used_commercially": boolean | null,"is_resident_in_germany": boolean | null,"is_student_or_trainee": boolean | null,"is_subsidized_housing": boolean | null,"is_victim_of_national_socialist_persecution": boolean | null,"is_wohngeld_first_application": boolean | null,"landlord_address": string | null,"landlord_name": string | null,"landlord_not_willing_reasons": string | null,"landlord_willing_to_continue": boolean | null,"last_entry_date": string | null,"last_habitual_residence_abroad": string | null,"last_name": string | null,"legal_gender": Database["public"]['Enums']["gender_type"] | null,"license_plate": string | null,"living_area": number | null,"lost_home_over_rent_debts": boolean | null,"lost_home_when": string | null,"lost_home_where": string | null,"main_tenant_name": string | null,"main_tenant_relationship": Database["public"]['Enums']["main_tenant_relationship_type"] | null,"maintenance_last_payment": string | null,"maintenance_order_amount": number | null,"maintenance_order_court_and_case_number": string | null,"maintenance_ordered_by_court": boolean | null,"maintenance_payment_amount": number | null,"maintenance_proceedings_kind": Database["public"]['Enums']["maintenance_proceedings_kind"] | null,"maintenance_waiver_kind": Database["public"]['Enums']["maintenance_waiver_kind"] | null,"marital_status": Database["public"]['Enums']["marital_status_type"] | null,"marital_status_since": string | null,"married_since": string | null,"merkzeichen": Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total": number | null,"monthly_income": number | null,"mortgage_admin_surcharge_monthly": number | null,"mortgage_amount": number | null,"mortgage_creditor": string | null,"mortgage_interest_monthly": number | null,"mortgage_interest_rate": number | null,"mortgage_repayment_monthly": number | null,"mother_address": string | null,"mother_employer": string | null,"mother_name": string | null,"mother_occupation": string | null,"nationality": string | null,"number_of_rooms": number | null,"one_time_payments_expected_amount": number | null,"one_time_payments_expected_date": string | null,"one_time_payments_expected_type": string | null,"other_information": string | null,"other_termination_reasons": string | null,"parental_maintenance_amount": number | null,"parental_maintenance_authority": string | null,"parental_maintenance_case_number": string | null,"parental_maintenance_last_payment": string | null,"parental_maintenance_set": boolean | null,"parental_maintenance_set_amount": number | null,"parental_maintenance_title_kind": Database["public"]['Enums']["maintenance_title_kind"] | null,"paternity_established": boolean | null,"pays_child_or_spousal_support": boolean | null,"pension_insurance_no": string | null,"pension_insurance_provider": string | null,"persons_in_household_count": number | null,"phone_number": string | null,"place_of_birth": string | null,"previous_address": string | null,"previous_benefits_authority": string | null,"previous_benefits_end_date": string | null,"previous_benefits_ref_no": string | null,"previous_benefits_start_date": string | null,"previous_rent_debts_amount": number | null,"previous_rent_debts_covered_by": string | null,"previous_rent_debts_when": string | null,"previous_stays_in_germany": string | null,"private_maintenance_agreement_amount_or_kind": string | null,"private_maintenance_agreement_lawyer": string | null,"professional_expenses": number | null,"property_address": string | null,"property_assessed_value": number | null,"property_charge_capital_levy": number | null,"property_charge_capitalised_bvg_basic_pension": number | null,"property_charge_chimney_sweep": number | null,"property_charge_drainage": number | null,"property_charge_fire_insurance": number | null,"property_charge_liability_insurance": number | null,"property_charge_mortgage_profit_levy": number | null,"property_charge_property_tax": number | null,"property_charge_street_cleaning": number | null,"property_charge_waste_collection": number | null,"property_charge_water_supply": number | null,"property_co_owners": string | null,"property_living_area": number | null,"property_market_value": number | null,"property_number_of_rooms": number | null,"property_plot_area": number | null,"property_tenants": string | null,"reasons_for_stay": string | null,"received_wage_replacement_last_5_years": boolean | null,"receives_citizens_benefit": boolean | null,"receives_housing_benefit": boolean | null,"receives_integration_assistance": boolean | null,"receives_maintenance_allowance": boolean | null,"receives_other_transfer_benefits": boolean | null,"receives_parental_maintenance": boolean | null,"receives_rent_contribution_from_others": boolean | null,"receives_support_from_others": boolean | null,"receives_unemployment_benefit": boolean | null,"receives_wohngeld_for_other_dwelling": boolean | null,"reduced_work_capacity_end_date": string | null,"reduced_work_capacity_is_permanent": boolean | null,"reduced_work_capacity_reason": string | null,"reduced_work_capacity_start_date": string | null,"related_to_landlord": boolean | null,"rent_arrears_amount": number | null,"rent_arrears_period": string | null,"rent_debt_assumption_application_date": string | null,"rent_debt_assumption_applied_at_employment_agency": boolean | null,"rent_debt_assumption_status": Database["public"]['Enums']["rent_debt_assumption_status"] | null,"rent_debt_instalments_impossible_reason": string | null,"rent_debt_landlord_action": Database["public"]['Enums']["rent_debt_landlord_action"] | null,"rent_debt_landlord_action_date": string | null,"rent_debt_reason": string | null,"rent_debt_remarks": string | null,"rent_paid_partly_by_third_party": boolean | null,"rent_paid_until": string | null,"rent_total": number | null,"residence_document_issued_by": string | null,"residence_document_kind": Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on": string | null,"residence_document_lawyer": string | null,"residence_document_valid_until": string | null,"residence_status": string | null,"resident_in_berlin_since": string | null,"resident_in_district_since": string | null,"school_address": string | null,"school_name": string | null,"second_nationality": string | null,"service_costs_included_in_rent": boolean | null,"social_security_type": Database["public"]['Enums']["social_security_type_type"] | null,"state": string | null,"street": string | null,"sublet_rent_income": number | null,"sublet_room_count": number | null,"sublet_status": Database["public"]['Enums']["sublet_status_type"] | null,"sublet_unrentable_reason": string | null,"tax_id": string | null,"tenancy_status": Database["public"]['Enums']["tenancy_status_type"] | null,"tenancy_terminated_on": string | null,"travel_document_issued_by": string | null,"travel_document_issued_on": string | null,"travel_document_kind": Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number": string | null,"travel_document_valid_until": string | null,"updated_at": string,"utility_arrears_kind": string | null,"vehicle_holder": string | null,"vehicle_make": string | null,"vehicle_year": string | null,"was_self_employed_last_5_years": boolean | null,"wohngeld_payment_to_applicant": boolean | null,"work_scope_and_type": string | null,"zip_code": string | null
                  }
                  ComputedFields: never
                  Insert: {
                    "ability_to_work"?: Database["public"]['Enums']["ability_to_work_type"] | null,"accomodation_type"?: Database["public"]['Enums']["accomodation_type"] | null,"account_holder"?: string | null,"apartment_floor_location"?: string | null,"are_one_time_payments_expected"?: boolean | null,"assets_description"?: string | null,"assets_exceed_wohngeld_threshold"?: boolean | null,"asylum_applied_on"?: string | null,"asylum_lawsuit_filed_on"?: string | null,"asylum_lawyer"?: string | null,"asylum_office"?: string | null,"asylum_rejected_on"?: string | null,"asylum_status"?: Database["public"]['Enums']["asylum_status_type"] | null,"attends_school"?: boolean | null,"authentik_id"?: string | null,"azr_number"?: string | null,"bank_name"?: string | null,"benefits_awaiting_decision_application_date"?: string | null,"benefits_awaiting_decision_office"?: string | null,"benefits_awaiting_decision_reference"?: string | null,"benefits_awaiting_decision_type"?: string | null,"bic"?: string | null,"birth_name"?: string | null,"cable_tv_costs"?: number | null,"can_work_at_least_3h_daily"?: boolean | null,"care_level"?: Database["public"]['Enums']["care_level_type"] | null,"cared_for_relatives_last_5_years"?: boolean | null,"city"?: string | null,"claims_pregnancy_additional_need"?: boolean | null,"commercially_used_area_sqm"?: number | null,"commute_distance_km"?: number | null,"consents_to_bank_statement_retention"?: boolean | null,"consents_to_registry_verification"?: boolean | null,"costly_nutrition_person_names"?: string | null,"created_at"?: string,"date_of_birth"?: string | null,"declaration_of_commitment_period"?: string | null,"declaration_of_commitment_sponsor"?: string | null,"demo_seed_fixture_hash"?: string | null,"did_military_or_voluntary_service_last_5_years"?: boolean | null,"disability_application_pending"?: boolean | null,"disability_valid_until"?: string | null,"displaced_issued_by"?: string | null,"displaced_issued_on"?: string | null,"displaced_status"?: Database["public"]['Enums']["displaced_status_type"] | null,"district"?: string | null,"divorce_before_1977_fault"?: string | null,"divorce_case_number"?: string | null,"divorce_court"?: string | null,"divorce_date"?: string | null,"education_or_study_subject"?: string | null,"email"?: string | null,"employer_name"?: string | null,"employment_office_customer_number"?: string | null,"employment_permission"?: Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by"?: string | null,"employment_permission_valid_until"?: string | null,"expecting_mother_due_date"?: string | null,"expecting_mother_first_name"?: string | null,"expecting_mother_last_name"?: string | null,"expects_future_income_change"?: boolean | null,"expects_rent_change"?: boolean | null,"father_address"?: string | null,"father_employer"?: string | null,"father_name"?: string | null,"father_occupation"?: string | null,"fcm_token"?: string | null,"first_name"?: string | null,"former_spouse_address"?: string | null,"former_spouse_date_of_birth"?: string | null,"former_spouse_date_of_death"?: string | null,"former_spouse_name"?: string | null,"former_spouse_no_pension_contributions_reason"?: string | null,"former_spouse_paid_pension_contributions"?: boolean | null,"former_spouse_pension_insurer"?: string | null,"free_housing_right_holder"?: string | null,"furnished_sublet_rent_income"?: number | null,"furnished_sublet_room_count"?: number | null,"further_gifted_assets"?: boolean | null,"garage_costs"?: number | null,"gave_away_assets_last_10_years"?: boolean | null,"gross_negligence_last_10_years"?: boolean | null,"had_rent_debts_before"?: boolean | null,"has_applied_for_asylum_benefits"?: boolean | null,"has_applied_for_benefits_awaiting_decision"?: boolean | null,"has_applied_for_sgb2_benefits"?: boolean | null,"has_assets"?: boolean | null,"has_child_with_substantial_income"?: boolean | null,"has_childcare_expenses"?: boolean | null,"has_costly_medical_nutrition"?: boolean | null,"has_custodian"?: boolean | null,"has_declaration_of_commitment"?: boolean | null,"has_disability_id"?: boolean | null,"has_garage_costs"?: boolean | null,"has_guardian"?: boolean | null,"has_household_energy_costs"?: boolean | null,"has_inpatient_facility_accommodation"?: boolean | null,"has_maintenance_proceedings"?: boolean | null,"has_motor_vehicle"?: boolean | null,"has_no_income"?: boolean | null,"has_other_assets"?: boolean | null,"has_other_residence"?: boolean | null,"has_other_termination_reasons"?: boolean | null,"has_permanent_reduction_in_earning_capacity"?: boolean | null,"has_private_maintenance_agreement"?: boolean | null,"has_real_estate"?: boolean | null,"has_received_previous_benefits"?: boolean | null,"has_savings_and_cash"?: boolean | null,"has_secondary_residence"?: boolean | null,"has_securities"?: boolean | null,"has_subsidised_private_pension"?: boolean | null,"has_transfer_contract_claims"?: boolean | null,"has_unavoidable_special_need"?: boolean | null,"has_utility_arrears"?: boolean | null,"has_valuables"?: boolean | null,"has_waived_maintenance"?: boolean | null,"have_parents_substantial_joint_income"?: boolean | null,"health_insurance_provider"?: string | null,"health_insurance_status"?: Database["public"]['Enums']["health_insurance_status_type"] | null,"heating_costs"?: number | null,"heating_type"?: string | null,"hot_water_costs"?: number | null,"house_number"?: string | null,"household_energy_costs"?: number | null,"household_member_died_recently"?: boolean | null,"household_size_will_change"?: boolean | null,"iban"?: string | null,"id"?: string,"id_document_issuing_authority"?: string | null,"id_document_valid_until"?: string | null,"identification_numbers"?: string | null,"inpatient_facility_assigned_until"?: string | null,"inpatient_facility_last_residence"?: string | null,"inpatient_facility_move_in_date"?: string | null,"is_care_dependent"?: boolean | null,"is_currently_employed"?: boolean | null,"is_german_citizen"?: boolean | null,"is_living_area_used_commercially"?: boolean | null,"is_resident_in_germany"?: boolean | null,"is_student_or_trainee"?: boolean | null,"is_subsidized_housing"?: boolean | null,"is_victim_of_national_socialist_persecution"?: boolean | null,"is_wohngeld_first_application"?: boolean | null,"landlord_address"?: string | null,"landlord_name"?: string | null,"landlord_not_willing_reasons"?: string | null,"landlord_willing_to_continue"?: boolean | null,"last_entry_date"?: string | null,"last_habitual_residence_abroad"?: string | null,"last_name"?: string | null,"legal_gender"?: Database["public"]['Enums']["gender_type"] | null,"license_plate"?: string | null,"living_area"?: number | null,"lost_home_over_rent_debts"?: boolean | null,"lost_home_when"?: string | null,"lost_home_where"?: string | null,"main_tenant_name"?: string | null,"main_tenant_relationship"?: Database["public"]['Enums']["main_tenant_relationship_type"] | null,"maintenance_last_payment"?: string | null,"maintenance_order_amount"?: number | null,"maintenance_order_court_and_case_number"?: string | null,"maintenance_ordered_by_court"?: boolean | null,"maintenance_payment_amount"?: number | null,"maintenance_proceedings_kind"?: Database["public"]['Enums']["maintenance_proceedings_kind"] | null,"maintenance_waiver_kind"?: Database["public"]['Enums']["maintenance_waiver_kind"] | null,"marital_status"?: Database["public"]['Enums']["marital_status_type"] | null,"marital_status_since"?: string | null,"married_since"?: string | null,"merkzeichen"?: Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total"?: number | null,"monthly_income"?: number | null,"mortgage_admin_surcharge_monthly"?: number | null,"mortgage_amount"?: number | null,"mortgage_creditor"?: string | null,"mortgage_interest_monthly"?: number | null,"mortgage_interest_rate"?: number | null,"mortgage_repayment_monthly"?: number | null,"mother_address"?: string | null,"mother_employer"?: string | null,"mother_name"?: string | null,"mother_occupation"?: string | null,"nationality"?: string | null,"number_of_rooms"?: number | null,"one_time_payments_expected_amount"?: number | null,"one_time_payments_expected_date"?: string | null,"one_time_payments_expected_type"?: string | null,"other_information"?: string | null,"other_termination_reasons"?: string | null,"parental_maintenance_amount"?: number | null,"parental_maintenance_authority"?: string | null,"parental_maintenance_case_number"?: string | null,"parental_maintenance_last_payment"?: string | null,"parental_maintenance_set"?: boolean | null,"parental_maintenance_set_amount"?: number | null,"parental_maintenance_title_kind"?: Database["public"]['Enums']["maintenance_title_kind"] | null,"paternity_established"?: boolean | null,"pays_child_or_spousal_support"?: boolean | null,"pension_insurance_no"?: string | null,"pension_insurance_provider"?: string | null,"persons_in_household_count"?: number | null,"phone_number"?: string | null,"place_of_birth"?: string | null,"previous_address"?: string | null,"previous_benefits_authority"?: string | null,"previous_benefits_end_date"?: string | null,"previous_benefits_ref_no"?: string | null,"previous_benefits_start_date"?: string | null,"previous_rent_debts_amount"?: number | null,"previous_rent_debts_covered_by"?: string | null,"previous_rent_debts_when"?: string | null,"previous_stays_in_germany"?: string | null,"private_maintenance_agreement_amount_or_kind"?: string | null,"private_maintenance_agreement_lawyer"?: string | null,"professional_expenses"?: number | null,"property_address"?: string | null,"property_assessed_value"?: number | null,"property_charge_capital_levy"?: number | null,"property_charge_capitalised_bvg_basic_pension"?: number | null,"property_charge_chimney_sweep"?: number | null,"property_charge_drainage"?: number | null,"property_charge_fire_insurance"?: number | null,"property_charge_liability_insurance"?: number | null,"property_charge_mortgage_profit_levy"?: number | null,"property_charge_property_tax"?: number | null,"property_charge_street_cleaning"?: number | null,"property_charge_waste_collection"?: number | null,"property_charge_water_supply"?: number | null,"property_co_owners"?: string | null,"property_living_area"?: number | null,"property_market_value"?: number | null,"property_number_of_rooms"?: number | null,"property_plot_area"?: number | null,"property_tenants"?: string | null,"reasons_for_stay"?: string | null,"received_wage_replacement_last_5_years"?: boolean | null,"receives_citizens_benefit"?: boolean | null,"receives_housing_benefit"?: boolean | null,"receives_integration_assistance"?: boolean | null,"receives_maintenance_allowance"?: boolean | null,"receives_other_transfer_benefits"?: boolean | null,"receives_parental_maintenance"?: boolean | null,"receives_rent_contribution_from_others"?: boolean | null,"receives_support_from_others"?: boolean | null,"receives_unemployment_benefit"?: boolean | null,"receives_wohngeld_for_other_dwelling"?: boolean | null,"reduced_work_capacity_end_date"?: string | null,"reduced_work_capacity_is_permanent"?: boolean | null,"reduced_work_capacity_reason"?: string | null,"reduced_work_capacity_start_date"?: string | null,"related_to_landlord"?: boolean | null,"rent_arrears_amount"?: number | null,"rent_arrears_period"?: string | null,"rent_debt_assumption_application_date"?: string | null,"rent_debt_assumption_applied_at_employment_agency"?: boolean | null,"rent_debt_assumption_status"?: Database["public"]['Enums']["rent_debt_assumption_status"] | null,"rent_debt_instalments_impossible_reason"?: string | null,"rent_debt_landlord_action"?: Database["public"]['Enums']["rent_debt_landlord_action"] | null,"rent_debt_landlord_action_date"?: string | null,"rent_debt_reason"?: string | null,"rent_debt_remarks"?: string | null,"rent_paid_partly_by_third_party"?: boolean | null,"rent_paid_until"?: string | null,"rent_total"?: number | null,"residence_document_issued_by"?: string | null,"residence_document_kind"?: Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on"?: string | null,"residence_document_lawyer"?: string | null,"residence_document_valid_until"?: string | null,"residence_status"?: string | null,"resident_in_berlin_since"?: string | null,"resident_in_district_since"?: string | null,"school_address"?: string | null,"school_name"?: string | null,"second_nationality"?: string | null,"service_costs_included_in_rent"?: boolean | null,"social_security_type"?: Database["public"]['Enums']["social_security_type_type"] | null,"state"?: string | null,"street"?: string | null,"sublet_rent_income"?: number | null,"sublet_room_count"?: number | null,"sublet_status"?: Database["public"]['Enums']["sublet_status_type"] | null,"sublet_unrentable_reason"?: string | null,"tax_id"?: string | null,"tenancy_status"?: Database["public"]['Enums']["tenancy_status_type"] | null,"tenancy_terminated_on"?: string | null,"travel_document_issued_by"?: string | null,"travel_document_issued_on"?: string | null,"travel_document_kind"?: Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number"?: string | null,"travel_document_valid_until"?: string | null,"updated_at"?: string,"utility_arrears_kind"?: string | null,"vehicle_holder"?: string | null,"vehicle_make"?: string | null,"vehicle_year"?: string | null,"was_self_employed_last_5_years"?: boolean | null,"wohngeld_payment_to_applicant"?: boolean | null,"work_scope_and_type"?: string | null,"zip_code"?: string | null
                  }
                  Update: {
                    "ability_to_work"?: Database["public"]['Enums']["ability_to_work_type"] | null,"accomodation_type"?: Database["public"]['Enums']["accomodation_type"] | null,"account_holder"?: string | null,"apartment_floor_location"?: string | null,"are_one_time_payments_expected"?: boolean | null,"assets_description"?: string | null,"assets_exceed_wohngeld_threshold"?: boolean | null,"asylum_applied_on"?: string | null,"asylum_lawsuit_filed_on"?: string | null,"asylum_lawyer"?: string | null,"asylum_office"?: string | null,"asylum_rejected_on"?: string | null,"asylum_status"?: Database["public"]['Enums']["asylum_status_type"] | null,"attends_school"?: boolean | null,"authentik_id"?: string | null,"azr_number"?: string | null,"bank_name"?: string | null,"benefits_awaiting_decision_application_date"?: string | null,"benefits_awaiting_decision_office"?: string | null,"benefits_awaiting_decision_reference"?: string | null,"benefits_awaiting_decision_type"?: string | null,"bic"?: string | null,"birth_name"?: string | null,"cable_tv_costs"?: number | null,"can_work_at_least_3h_daily"?: boolean | null,"care_level"?: Database["public"]['Enums']["care_level_type"] | null,"cared_for_relatives_last_5_years"?: boolean | null,"city"?: string | null,"claims_pregnancy_additional_need"?: boolean | null,"commercially_used_area_sqm"?: number | null,"commute_distance_km"?: number | null,"consents_to_bank_statement_retention"?: boolean | null,"consents_to_registry_verification"?: boolean | null,"costly_nutrition_person_names"?: string | null,"created_at"?: string,"date_of_birth"?: string | null,"declaration_of_commitment_period"?: string | null,"declaration_of_commitment_sponsor"?: string | null,"demo_seed_fixture_hash"?: string | null,"did_military_or_voluntary_service_last_5_years"?: boolean | null,"disability_application_pending"?: boolean | null,"disability_valid_until"?: string | null,"displaced_issued_by"?: string | null,"displaced_issued_on"?: string | null,"displaced_status"?: Database["public"]['Enums']["displaced_status_type"] | null,"district"?: string | null,"divorce_before_1977_fault"?: string | null,"divorce_case_number"?: string | null,"divorce_court"?: string | null,"divorce_date"?: string | null,"education_or_study_subject"?: string | null,"email"?: string | null,"employer_name"?: string | null,"employment_office_customer_number"?: string | null,"employment_permission"?: Database["public"]['Enums']["employment_permission_type"] | null,"employment_permission_issued_by"?: string | null,"employment_permission_valid_until"?: string | null,"expecting_mother_due_date"?: string | null,"expecting_mother_first_name"?: string | null,"expecting_mother_last_name"?: string | null,"expects_future_income_change"?: boolean | null,"expects_rent_change"?: boolean | null,"father_address"?: string | null,"father_employer"?: string | null,"father_name"?: string | null,"father_occupation"?: string | null,"fcm_token"?: string | null,"first_name"?: string | null,"former_spouse_address"?: string | null,"former_spouse_date_of_birth"?: string | null,"former_spouse_date_of_death"?: string | null,"former_spouse_name"?: string | null,"former_spouse_no_pension_contributions_reason"?: string | null,"former_spouse_paid_pension_contributions"?: boolean | null,"former_spouse_pension_insurer"?: string | null,"free_housing_right_holder"?: string | null,"furnished_sublet_rent_income"?: number | null,"furnished_sublet_room_count"?: number | null,"further_gifted_assets"?: boolean | null,"garage_costs"?: number | null,"gave_away_assets_last_10_years"?: boolean | null,"gross_negligence_last_10_years"?: boolean | null,"had_rent_debts_before"?: boolean | null,"has_applied_for_asylum_benefits"?: boolean | null,"has_applied_for_benefits_awaiting_decision"?: boolean | null,"has_applied_for_sgb2_benefits"?: boolean | null,"has_assets"?: boolean | null,"has_child_with_substantial_income"?: boolean | null,"has_childcare_expenses"?: boolean | null,"has_costly_medical_nutrition"?: boolean | null,"has_custodian"?: boolean | null,"has_declaration_of_commitment"?: boolean | null,"has_disability_id"?: boolean | null,"has_garage_costs"?: boolean | null,"has_guardian"?: boolean | null,"has_household_energy_costs"?: boolean | null,"has_inpatient_facility_accommodation"?: boolean | null,"has_maintenance_proceedings"?: boolean | null,"has_motor_vehicle"?: boolean | null,"has_no_income"?: boolean | null,"has_other_assets"?: boolean | null,"has_other_residence"?: boolean | null,"has_other_termination_reasons"?: boolean | null,"has_permanent_reduction_in_earning_capacity"?: boolean | null,"has_private_maintenance_agreement"?: boolean | null,"has_real_estate"?: boolean | null,"has_received_previous_benefits"?: boolean | null,"has_savings_and_cash"?: boolean | null,"has_secondary_residence"?: boolean | null,"has_securities"?: boolean | null,"has_subsidised_private_pension"?: boolean | null,"has_transfer_contract_claims"?: boolean | null,"has_unavoidable_special_need"?: boolean | null,"has_utility_arrears"?: boolean | null,"has_valuables"?: boolean | null,"has_waived_maintenance"?: boolean | null,"have_parents_substantial_joint_income"?: boolean | null,"health_insurance_provider"?: string | null,"health_insurance_status"?: Database["public"]['Enums']["health_insurance_status_type"] | null,"heating_costs"?: number | null,"heating_type"?: string | null,"hot_water_costs"?: number | null,"house_number"?: string | null,"household_energy_costs"?: number | null,"household_member_died_recently"?: boolean | null,"household_size_will_change"?: boolean | null,"iban"?: string | null,"id"?: string,"id_document_issuing_authority"?: string | null,"id_document_valid_until"?: string | null,"identification_numbers"?: string | null,"inpatient_facility_assigned_until"?: string | null,"inpatient_facility_last_residence"?: string | null,"inpatient_facility_move_in_date"?: string | null,"is_care_dependent"?: boolean | null,"is_currently_employed"?: boolean | null,"is_german_citizen"?: boolean | null,"is_living_area_used_commercially"?: boolean | null,"is_resident_in_germany"?: boolean | null,"is_student_or_trainee"?: boolean | null,"is_subsidized_housing"?: boolean | null,"is_victim_of_national_socialist_persecution"?: boolean | null,"is_wohngeld_first_application"?: boolean | null,"landlord_address"?: string | null,"landlord_name"?: string | null,"landlord_not_willing_reasons"?: string | null,"landlord_willing_to_continue"?: boolean | null,"last_entry_date"?: string | null,"last_habitual_residence_abroad"?: string | null,"last_name"?: string | null,"legal_gender"?: Database["public"]['Enums']["gender_type"] | null,"license_plate"?: string | null,"living_area"?: number | null,"lost_home_over_rent_debts"?: boolean | null,"lost_home_when"?: string | null,"lost_home_where"?: string | null,"main_tenant_name"?: string | null,"main_tenant_relationship"?: Database["public"]['Enums']["main_tenant_relationship_type"] | null,"maintenance_last_payment"?: string | null,"maintenance_order_amount"?: number | null,"maintenance_order_court_and_case_number"?: string | null,"maintenance_ordered_by_court"?: boolean | null,"maintenance_payment_amount"?: number | null,"maintenance_proceedings_kind"?: Database["public"]['Enums']["maintenance_proceedings_kind"] | null,"maintenance_waiver_kind"?: Database["public"]['Enums']["maintenance_waiver_kind"] | null,"marital_status"?: Database["public"]['Enums']["marital_status_type"] | null,"marital_status_since"?: string | null,"married_since"?: string | null,"merkzeichen"?: Database["public"]['Enums']["disability_merkzeichen_type"] | null,"monthly_expenses_total"?: number | null,"monthly_income"?: number | null,"mortgage_admin_surcharge_monthly"?: number | null,"mortgage_amount"?: number | null,"mortgage_creditor"?: string | null,"mortgage_interest_monthly"?: number | null,"mortgage_interest_rate"?: number | null,"mortgage_repayment_monthly"?: number | null,"mother_address"?: string | null,"mother_employer"?: string | null,"mother_name"?: string | null,"mother_occupation"?: string | null,"nationality"?: string | null,"number_of_rooms"?: number | null,"one_time_payments_expected_amount"?: number | null,"one_time_payments_expected_date"?: string | null,"one_time_payments_expected_type"?: string | null,"other_information"?: string | null,"other_termination_reasons"?: string | null,"parental_maintenance_amount"?: number | null,"parental_maintenance_authority"?: string | null,"parental_maintenance_case_number"?: string | null,"parental_maintenance_last_payment"?: string | null,"parental_maintenance_set"?: boolean | null,"parental_maintenance_set_amount"?: number | null,"parental_maintenance_title_kind"?: Database["public"]['Enums']["maintenance_title_kind"] | null,"paternity_established"?: boolean | null,"pays_child_or_spousal_support"?: boolean | null,"pension_insurance_no"?: string | null,"pension_insurance_provider"?: string | null,"persons_in_household_count"?: number | null,"phone_number"?: string | null,"place_of_birth"?: string | null,"previous_address"?: string | null,"previous_benefits_authority"?: string | null,"previous_benefits_end_date"?: string | null,"previous_benefits_ref_no"?: string | null,"previous_benefits_start_date"?: string | null,"previous_rent_debts_amount"?: number | null,"previous_rent_debts_covered_by"?: string | null,"previous_rent_debts_when"?: string | null,"previous_stays_in_germany"?: string | null,"private_maintenance_agreement_amount_or_kind"?: string | null,"private_maintenance_agreement_lawyer"?: string | null,"professional_expenses"?: number | null,"property_address"?: string | null,"property_assessed_value"?: number | null,"property_charge_capital_levy"?: number | null,"property_charge_capitalised_bvg_basic_pension"?: number | null,"property_charge_chimney_sweep"?: number | null,"property_charge_drainage"?: number | null,"property_charge_fire_insurance"?: number | null,"property_charge_liability_insurance"?: number | null,"property_charge_mortgage_profit_levy"?: number | null,"property_charge_property_tax"?: number | null,"property_charge_street_cleaning"?: number | null,"property_charge_waste_collection"?: number | null,"property_charge_water_supply"?: number | null,"property_co_owners"?: string | null,"property_living_area"?: number | null,"property_market_value"?: number | null,"property_number_of_rooms"?: number | null,"property_plot_area"?: number | null,"property_tenants"?: string | null,"reasons_for_stay"?: string | null,"received_wage_replacement_last_5_years"?: boolean | null,"receives_citizens_benefit"?: boolean | null,"receives_housing_benefit"?: boolean | null,"receives_integration_assistance"?: boolean | null,"receives_maintenance_allowance"?: boolean | null,"receives_other_transfer_benefits"?: boolean | null,"receives_parental_maintenance"?: boolean | null,"receives_rent_contribution_from_others"?: boolean | null,"receives_support_from_others"?: boolean | null,"receives_unemployment_benefit"?: boolean | null,"receives_wohngeld_for_other_dwelling"?: boolean | null,"reduced_work_capacity_end_date"?: string | null,"reduced_work_capacity_is_permanent"?: boolean | null,"reduced_work_capacity_reason"?: string | null,"reduced_work_capacity_start_date"?: string | null,"related_to_landlord"?: boolean | null,"rent_arrears_amount"?: number | null,"rent_arrears_period"?: string | null,"rent_debt_assumption_application_date"?: string | null,"rent_debt_assumption_applied_at_employment_agency"?: boolean | null,"rent_debt_assumption_status"?: Database["public"]['Enums']["rent_debt_assumption_status"] | null,"rent_debt_instalments_impossible_reason"?: string | null,"rent_debt_landlord_action"?: Database["public"]['Enums']["rent_debt_landlord_action"] | null,"rent_debt_landlord_action_date"?: string | null,"rent_debt_reason"?: string | null,"rent_debt_remarks"?: string | null,"rent_paid_partly_by_third_party"?: boolean | null,"rent_paid_until"?: string | null,"rent_total"?: number | null,"residence_document_issued_by"?: string | null,"residence_document_kind"?: Database["public"]['Enums']["residence_document_kind"] | null,"residence_document_lawsuit_filed_on"?: string | null,"residence_document_lawyer"?: string | null,"residence_document_valid_until"?: string | null,"residence_status"?: string | null,"resident_in_berlin_since"?: string | null,"resident_in_district_since"?: string | null,"school_address"?: string | null,"school_name"?: string | null,"second_nationality"?: string | null,"service_costs_included_in_rent"?: boolean | null,"social_security_type"?: Database["public"]['Enums']["social_security_type_type"] | null,"state"?: string | null,"street"?: string | null,"sublet_rent_income"?: number | null,"sublet_room_count"?: number | null,"sublet_status"?: Database["public"]['Enums']["sublet_status_type"] | null,"sublet_unrentable_reason"?: string | null,"tax_id"?: string | null,"tenancy_status"?: Database["public"]['Enums']["tenancy_status_type"] | null,"tenancy_terminated_on"?: string | null,"travel_document_issued_by"?: string | null,"travel_document_issued_on"?: string | null,"travel_document_kind"?: Database["public"]['Enums']["travel_document_kind"] | null,"travel_document_number"?: string | null,"travel_document_valid_until"?: string | null,"updated_at"?: string,"utility_arrears_kind"?: string | null,"vehicle_holder"?: string | null,"vehicle_make"?: string | null,"vehicle_year"?: string | null,"was_self_employed_last_5_years"?: boolean | null,"wohngeld_payment_to_applicant"?: boolean | null,"work_scope_and_type"?: string | null,"zip_code"?: string | null
                  }
                  Relationships: [
                    
                  ]
                }
          }
          Views: {
            [_ in never]: never
          }
          Functions: {
            "recompute_monthly_expenses_total":
{ Args: { "p_person_id": string,"p_user_id": string }; Returns: undefined
                           }
          }
          Enums: {
            "ability_to_work_type": "Fully able"|"Temporarily disabled"|"Permanently disabled","accomodation_type": "Rental Apartment"|"Own Home"|"Condominium"|"Relative"|"Shared Household","asset_type": "Savings and Cash"|"Securities"|"Valuables"|"Gifted Assets"|"Motor Vehicle"|"Real Estate"|"Subsidised Private Pension"|"Transfer Contract Claims"|"Other Assets","association_type": "Spouse"|"Registered Partner"|"Cohabiting Partner"|"Child"|"Parent"|"Other Relative"|"Other","asylum_status_type": "Not Applied"|"Applied"|"Follow-up Application"|"Second Application","benefit_claim_kind": "Pending Application"|"Expected One-Time Payment","care_level_type": "Pflegegrad 1"|"Pflegegrad 2"|"Pflegegrad 3"|"Pflegegrad 4"|"Pflegegrad 5","chat_message_role_type": "user"|"assistant"|"system"|"tool","conversation_status_type": "in_progress"|"closed","disability_merkzeichen_type": "G"|"aG"|"H"|"B"|"Bl"|"Gl"|"TBl"|"RF"|"1 Kl"|"EB"|"VB"|"T","displaced_status_type": "none"|"Expellee (Resettler)"|"Displaced Person (Resettler)"|"Late Resettler"|"Spouse or Descendant of a Late Resettler"|"Soviet Zone Refugee","document_status_type": "processing"|"completed"|"failed"|"ready_for_review"|"verified","employment_permission_type": "Not Permitted"|"Permitted Unlimited"|"Permitted Limited","expense_type": "Income Tax"|"Health Insurance"|"Care Insurance"|"Unemployment Insurance"|"Pension Insurance"|"Church Tax"|"Accident Insurance"|"Retirement Provision"|"Household Contents Insurance"|"Funeral Insurance"|"Life Insurance"|"Liability Insurance"|"Work Equipment"|"Professional Association Fees"|"Double Household"|"Commute Public Transport"|"Commute Car"|"Commute Small Car"|"Commute Motorcycle"|"Commute Moped"|"Commute Other","gender_type": "Male"|"Female"|"Diverse","health_insurance_status_type": "Compulsory Insurance"|"Voluntary Insurance"|"Family Insurance"|"Private Insurance"|"Care by Health Funds under § 264 SGB V","income_type": "Employment"|"Health Insurance Benefits"|"Business"|"Agriculture and Forestry"|"Other Self-Employment"|"Rental and Leasing"|"Housing Benefit"|"Pension"|"Social Assistance"|"Basic Security Benefits"|"Asylum Seeker Benefits"|"Federal War Victims Relief"|"Equalisation of Burdens"|"Employment Agency Benefits"|"Child Benefit"|"Child Benefit Supplement"|"Parental Allowance"|"Education Grant"|"Alimony"|"Alimony Advance"|"Private Monetary Claims"|"Tax Refund"|"Capital Income"|"Other Income"|"Old-Age Pension"|"Reduced Earning Capacity Pension"|"Survivor Pension","main_tenant_relationship_type": "Relative"|"Shared Household","maintenance_proceedings_kind": "Application"|"Interim Order Application","maintenance_title_kind": "Judgment or Order"|"Certificate","maintenance_waiver_kind": "Settlement"|"Private Agreement","marital_status_type": "Single"|"Married"|"Cohabiting"|"Permanently Separated"|"Registered Civil Partnership"|"Divorced"|"Widowed","rent_debt_assumption_status": "Rejected"|"Pending","rent_debt_landlord_action": "None"|"Reminder"|"Termination"|"Termination Without Notice"|"Lawsuit"|"Eviction Notice","residence_document_kind": "Settlement Permit"|"Visa"|"Humanitarian Residence Permit"|"Other Residence Permit"|"Asylum Seeker Permit"|"Toleration"|"Fictional Certificate Deportation Suspended"|"Fictional Certificate Residence Permitted"|"Not Received","social_security_type_type": "None"|"Pension Insurance"|"Long-term Care Insurance","status_type": "in_progress"|"completed"|"submitted","sublet_status_type": "Sublet"|"Can Be Sublet"|"Cannot Be Sublet","tenancy_status_type": "Main Tenant"|"Subtenant","travel_document_kind": "Passport"|"Passport Retention Certificate"|"Border Crossing Certificate","tutorial_status_type": "in_progress"|"completed"
          }
          CompositeTypes: {
            [_ in never]: never
          }
        }
}

type DatabaseWithoutInternals = Omit<Database, '__InternalSupabase'>

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never = never
> = DefaultSchemaTableNameOrOptions extends { schema: keyof DatabaseWithoutInternals }
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
  ? (DefaultSchema["Tables"] & DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
      Row: infer R
    }
    ? R
    : never
  : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never = never
> = DefaultSchemaTableNameOrOptions extends { schema: keyof DatabaseWithoutInternals }
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
  ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
      Insert: infer I
    }
    ? I
    : never
  : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never = never
> = DefaultSchemaTableNameOrOptions extends { schema: keyof DatabaseWithoutInternals }
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
  ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
      Update: infer U
    }
    ? U
    : never
  : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never = never
> = DefaultSchemaEnumNameOrOptions extends { schema: keyof DatabaseWithoutInternals }
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
  ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
  : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never = never
> = PublicCompositeTypeNameOrOptions extends { schema: keyof DatabaseWithoutInternals }
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
  ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
  : never

export const Constants = {
  "public": {
          Enums: {
            "ability_to_work_type": ["Fully able", "Temporarily disabled", "Permanently disabled"],"accomodation_type": ["Rental Apartment", "Own Home", "Condominium", "Relative", "Shared Household"],"asset_type": ["Savings and Cash", "Securities", "Valuables", "Gifted Assets", "Motor Vehicle", "Real Estate", "Subsidised Private Pension", "Transfer Contract Claims", "Other Assets"],"association_type": ["Spouse", "Registered Partner", "Cohabiting Partner", "Child", "Parent", "Other Relative", "Other"],"asylum_status_type": ["Not Applied", "Applied", "Follow-up Application", "Second Application"],"benefit_claim_kind": ["Pending Application", "Expected One-Time Payment"],"care_level_type": ["Pflegegrad 1", "Pflegegrad 2", "Pflegegrad 3", "Pflegegrad 4", "Pflegegrad 5"],"chat_message_role_type": ["user", "assistant", "system", "tool"],"conversation_status_type": ["in_progress", "closed"],"disability_merkzeichen_type": ["G", "aG", "H", "B", "Bl", "Gl", "TBl", "RF", "1 Kl", "EB", "VB", "T"],"displaced_status_type": ["none", "Expellee (Resettler)", "Displaced Person (Resettler)", "Late Resettler", "Spouse or Descendant of a Late Resettler", "Soviet Zone Refugee"],"document_status_type": ["processing", "completed", "failed", "ready_for_review", "verified"],"employment_permission_type": ["Not Permitted", "Permitted Unlimited", "Permitted Limited"],"expense_type": ["Income Tax", "Health Insurance", "Care Insurance", "Unemployment Insurance", "Pension Insurance", "Church Tax", "Accident Insurance", "Retirement Provision", "Household Contents Insurance", "Funeral Insurance", "Life Insurance", "Liability Insurance", "Work Equipment", "Professional Association Fees", "Double Household", "Commute Public Transport", "Commute Car", "Commute Small Car", "Commute Motorcycle", "Commute Moped", "Commute Other"],"gender_type": ["Male", "Female", "Diverse"],"health_insurance_status_type": ["Compulsory Insurance", "Voluntary Insurance", "Family Insurance", "Private Insurance", "Care by Health Funds under § 264 SGB V"],"income_type": ["Employment", "Health Insurance Benefits", "Business", "Agriculture and Forestry", "Other Self-Employment", "Rental and Leasing", "Housing Benefit", "Pension", "Social Assistance", "Basic Security Benefits", "Asylum Seeker Benefits", "Federal War Victims Relief", "Equalisation of Burdens", "Employment Agency Benefits", "Child Benefit", "Child Benefit Supplement", "Parental Allowance", "Education Grant", "Alimony", "Alimony Advance", "Private Monetary Claims", "Tax Refund", "Capital Income", "Other Income", "Old-Age Pension", "Reduced Earning Capacity Pension", "Survivor Pension"],"main_tenant_relationship_type": ["Relative", "Shared Household"],"maintenance_proceedings_kind": ["Application", "Interim Order Application"],"maintenance_title_kind": ["Judgment or Order", "Certificate"],"maintenance_waiver_kind": ["Settlement", "Private Agreement"],"marital_status_type": ["Single", "Married", "Cohabiting", "Permanently Separated", "Registered Civil Partnership", "Divorced", "Widowed"],"rent_debt_assumption_status": ["Rejected", "Pending"],"rent_debt_landlord_action": ["None", "Reminder", "Termination", "Termination Without Notice", "Lawsuit", "Eviction Notice"],"residence_document_kind": ["Settlement Permit", "Visa", "Humanitarian Residence Permit", "Other Residence Permit", "Asylum Seeker Permit", "Toleration", "Fictional Certificate Deportation Suspended", "Fictional Certificate Residence Permitted", "Not Received"],"social_security_type_type": ["None", "Pension Insurance", "Long-term Care Insurance"],"status_type": ["in_progress", "completed", "submitted"],"sublet_status_type": ["Sublet", "Can Be Sublet", "Cannot Be Sublet"],"tenancy_status_type": ["Main Tenant", "Subtenant"],"travel_document_kind": ["Passport", "Passport Retention Certificate", "Border Crossing Certificate"],"tutorial_status_type": ["in_progress", "completed"]
          }
        }
} as const
