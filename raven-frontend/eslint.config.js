import js from "@eslint/js";
import ts from "typescript-eslint";
import svelte from "eslint-plugin-svelte";
import globals from "globals";

export default [
    js.configs.recommended,
    ...ts.configs.recommended,
    ...svelte.configs["flat/recommended"],
    {
        languageOptions: {
            globals: {
                ...globals.browser,
            },
        },
        rules: {
            "@typescript-eslint/no-explicit-any": "off",
            "@typescript-eslint/no-unused-vars": [
                "warn",
                { argsIgnorePattern: "^_", varsIgnorePattern: "^_" },
            ],
            "no-prototype-builtins": "warn",
            "no-empty": "warn",
        },
    },
    {
        files: ["**/*.svelte"],
        languageOptions: {
            parserOptions: {
                parser: ts.parser,
            },
        },
        rules: {
            // A11y violations are audit-tier-1 cleanup (item 1.11); demoted to
            // warnings so they surface without blocking the tooling gate.
            "svelte/valid-compile": "warn",
            "svelte/no-at-html-tags": "warn",
        },
    },
    {
        ignores: ["dist/", "node_modules/", "src/uikit.d.ts", ".svelte-kit/"],
    },
];
