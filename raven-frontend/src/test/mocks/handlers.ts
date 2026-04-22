import { http, HttpResponse } from "msw";
import {
    sampleGeneration,
    samplePromptingStrategy,
    sampleRating,
    sampleReport,
    sampleTemplate,
} from "./fixtures";

const BASE = "http://127.0.0.1:8000";

export const handlers = [
    // Reports
    http.get(`${BASE}/reports`, () =>
        HttpResponse.json({ total: 1, count: 1, offset: 0, items: [sampleReport] }),
    ),
    http.get(`${BASE}/reports/:id`, () => HttpResponse.json(sampleReport)),
    http.post(`${BASE}/reports/`, () => HttpResponse.json(sampleReport)),
    http.delete(`${BASE}/reports/:id`, () => HttpResponse.json({ ok: true })),
    http.get(`${BASE}/reports/collections/`, () => HttpResponse.json([])),

    // Templates
    http.get(`${BASE}/templates`, () => HttpResponse.json([sampleTemplate])),
    http.post(`${BASE}/template`, () => HttpResponse.json(sampleTemplate)),
    http.delete(`${BASE}/template/:id`, () => HttpResponse.json({ ok: true })),

    // Generations
    http.get(`${BASE}/generations/`, () =>
        HttpResponse.json({ generations: [sampleGeneration], total: 1 }),
    ),
    http.get(`${BASE}/generations/:id`, () =>
        HttpResponse.json({
            result_parsed: sampleGeneration.result_parsed,
            result_parsed_raw: { diagnosis: "improving" },
            generation: sampleGeneration,
        }),
    ),

    // Ratings
    http.get(`${BASE}/ratings/generations/:id/ratings`, () =>
        HttpResponse.json({ ratings: [sampleRating] }),
    ),
    http.get(`${BASE}/ratings/:id`, () => HttpResponse.json(sampleRating)),
    http.get(`${BASE}/ratings/:id/items`, () => HttpResponse.json([])),
    http.post(`${BASE}/ratings/:id`, () => HttpResponse.json(sampleRating)),
    http.post(`${BASE}/ratings/:id/auto-fill`, () => HttpResponse.json([])),

    // Prompting strategies
    http.get(`${BASE}/promptingstrategy/`, () => HttpResponse.json([samplePromptingStrategy])),

    // Providers
    http.get(`${BASE}/providers`, () =>
        HttpResponse.json({
            providers: [
                {
                    id: "ollama",
                    name: "Ollama Local",
                    description: "Local LLM",
                    models: [{ id: "llama3.2:3b", name: "Llama 3.2 3B" }],
                },
            ],
        }),
    ),
];
