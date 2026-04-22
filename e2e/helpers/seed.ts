import reports from "../fixtures/reports.json" with { type: "json" };
import templates from "../fixtures/templates.json" with { type: "json" };
import strategies from "../fixtures/strategies.json" with { type: "json" };

const BACKEND = process.env.RAVEN_BACKEND_URL || "http://localhost:8001";

export interface SeededIds {
    reportIds: number[];
    templateIds: number[];
    strategyIds: number[];
}

export async function seedAll(): Promise<SeededIds> {
    const out: SeededIds = { reportIds: [], templateIds: [], strategyIds: [] };

    for (const r of reports) {
        const res = await fetch(`${BACKEND}/reports/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(r),
        });
        if (!res.ok) throw new Error(`seed report failed: ${res.status} ${await res.text()}`);
        out.reportIds.push((await res.json()).id);
    }

    // Template POST body uses { name, model_schema } - the backend maps model_schema -> schema_model_json
    for (const t of templates) {
        const res = await fetch(`${BACKEND}/template/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: t.name, model_schema: t.model_schema }),
        });
        if (!res.ok) throw new Error(`seed template failed: ${res.status} ${await res.text()}`);
        out.templateIds.push((await res.json()).id);
    }

    for (const s of strategies) {
        const res = await fetch(`${BACKEND}/promptingstrategy/`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ filename: s.filename }),
        });
        if (!res.ok) throw new Error(`seed strategy failed: ${res.status} ${await res.text()}`);
        out.strategyIds.push((await res.json()).id);
    }

    return out;
}
