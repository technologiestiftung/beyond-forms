from src.chat_cards import MAX_TEXT_LENGTH

SHOW_CARD_TOOL_NAME = "show_card"

AVAILABLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_user_table_schema",
            "description": "Returns the database schema for the user-related table. Call this FIRST if you don't know the exact field names to update.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_user_data",
            "description": "Updates the user's data in the database. Use get_user_table_schema first to find valid fields.",
            "parameters": {
                "type": "object",
                "properties": {
                    "updates": {
                        "type": "object",
                        "description": "A dictionary of field names and their new values (e.g. {'rent_total': 550.0}).",
                    },
                },
                "required": ["updates"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_data",
            "description": "Returns all data currently stored about the user, including their address. \
                            **CALL THIS FIRST** when the user asks location-based questions like 'where is my nearest social welfare office?' to check if address information is available.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_progress_status",
            "description": "Checks the progress of the user's application and returns the completed percentage and missing fields.",
            "parameters": {},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "berlin_social_services_knowledge_base",
            "description": "Search official Berlin social services documentation, including Grundsicherung (basic income support) regulations, eligibility criteria, application processes, \
            and locations of social offices (Sozialämter) in all Berlin districts (Bezirke). Use this for ANY question about social benefits, welfare offices, or district-specific social services in Berlin.",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                },
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": SHOW_CARD_TOOL_NAME,
            "description": "Shows a quick answer inside the chat, options to tap or a list to pick from, so the user "
            "need not type. Use it while helping with an application, when you ask questions with a fixed set of "
            "answers, with one short, natural sentence before it. Only the open quick answers the application state "
            "lists can go on a card; put questions that belong together on one card. Ask like a person would in "
            "conversation; not while the user is explaining something or asking you something: answer them first.",
            "parameters": {
                "type": "object",
                "properties": {
                    "fields": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "The open quick answers this card asks, from the application state's "
                        "list; the ones that belong together",
                    },
                    "person": {
                        "type": "string",
                        "description": "Who the answer is about: leave it out for the user, `partner` for their "
                        "spouse or partner, or the id of another person in the household from get_user_data. Ids are "
                        "internal: never show them to the user",
                    },
                    "question": {
                        "type": "string",
                        "maxLength": MAX_TEXT_LENGTH,
                        "description": "The question, in the language of the conversation",
                    },
                    "hint": {
                        "type": "string",
                        "maxLength": MAX_TEXT_LENGTH,
                        "description": "Optional short explanation below the question",
                    },
                    "labels": {
                        "type": "object",
                        "description": f"A short label for each input key, at most {MAX_TEXT_LENGTH} characters",
                    },
                    "option_labels": {
                        "type": "object",
                        "description": "For each choice input key, an object with a label per option value, "
                        f"at most {MAX_TEXT_LENGTH} characters",
                    },
                },
                "required": ["fields", "question", "labels"],
            },
        },
    },
]
