import { defineConfig } from "vitest/config";
import { svelte, vitePreprocess } from "@sveltejs/vite-plugin-svelte";

export default defineConfig({
    plugins: [
        svelte({
            // Override svelte.config.js preprocessors: skip CSS preprocessing in tests
            // (Vite 6 PartialEnvironment bug with preprocessCSS in jsdom)
            // Svelte 5 handles TypeScript natively, so no script preprocessor needed.
            preprocess: vitePreprocess({ style: false }),
            configFile: false,
        }),
    ],
    resolve: {
        conditions: ["browser"],
    },
    test: {
        globals: true,
        environment: "jsdom",
        setupFiles: ["./src/test/setup.ts"],
        include: ["src/**/*.{test,spec}.{ts,svelte.ts}"],
        coverage: {
            provider: "v8",
            reporter: ["text", "html", "json-summary"],
            include: ["src/lib/**/*.{ts,svelte,svelte.ts}"],
            exclude: ["src/lib/**/*.test.ts", "src/test/**", "src/assets/**", "src/uikit.d.ts"],
            thresholds: {
                lines: 50,
                statements: 50,
                branches: 40,
                // V8 coverage cannot track Svelte component internal functions through
                // source maps - every .svelte file reports 0 covered functions even when
                // fully mounted and exercised. Only plain .ts functions are countable.
                // Keep this threshold low to avoid false gate failures with V8 provider.
                functions: 5,
            },
        },
    },
});
