const BACKEND = process.env.RAVEN_BACKEND_URL || "http://localhost:8001";

export async function resetDatabase(): Promise<void> {
    const res = await fetch(`${BACKEND}/test/reset`, { method: "POST" });
    if (!res.ok) {
        throw new Error(`/test/reset failed: ${res.status} ${res.statusText}`);
    }
}
