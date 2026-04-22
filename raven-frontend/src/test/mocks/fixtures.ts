export const sampleReport = {
    id: 1,
    text: "Patient shows improvement.",
    hash: "abc123",
    patient_id: "PAT001",
    modality: "CT",
    date: "2026-04-01T10:00:00",
    report_number_day: 1,
};

export const sampleTemplate = {
    id: 1,
    name: "BasicReport",
    schema_model_json: {
        title: "BasicReport",
        type: "object",
        properties: {
            diagnosis: { type: "string" },
            diagnosis__source: { type: "string" },
            severity: { type: "string" },
            severity__source: { type: "string" },
        },
    },
    created_at: "2026-04-01T10:00:00",
    updated_at: "2026-04-01T10:00:00",
};

export const sampleGeneration = {
    id: 1,
    prompt_eval_duration: 100,
    eval_duration: 100,
    input_text: "Patient shows improvement.",
    response: '{"diagnosis": "improving"}',
    result_parsed: { diagnosis: { value: "improving", source: null } },
    provider: "ollama",
    template_id: 1,
    load_duration: 10,
    total_duration: 210,
    prompt_eval_count: 50,
    eval_count: 30,
    template: "",
    prompt: "",
    validation_success: true,
    model: "llama3.2:3b",
    report_id: 1,
    created_at: "2026-04-01T10:00:00",
    options: "",
};

export const sampleRating = {
    id: 1,
    generation_id: 1,
    created_at: "2026-04-01T10:00:00",
    item_count: 2,
    complete: false,
};

export const samplePromptingStrategy = {
    id: 2,
    name: "Basic zero-shot",
    filename: "basic_zeroshot.py",
    description: "Default zero-shot",
    created_at: "2026-04-01T10:00:00",
    updated_at: "2026-04-01T10:00:00",
};
