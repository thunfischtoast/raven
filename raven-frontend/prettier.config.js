export default {
    plugins: ["prettier-plugin-svelte"],
    singleQuote: false,
    semi: true,
    tabWidth: 4,
    printWidth: 100,
    overrides: [
        {
            files: "*.svelte",
            options: { parser: "svelte" },
        },
    ],
};
