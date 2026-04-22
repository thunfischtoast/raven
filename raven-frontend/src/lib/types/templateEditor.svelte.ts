export type Field = {
    name: string;
    key: string;
    type: "string" | "int" | "float" | "bool" | "list" | "literal";
    values?: string[];
    min?: number;
    max?: number;
};

export type TemplateMetadata = {
    name: string;
    title?: string;
    description?: string;
};

export type FieldSchema = {
    type?: string | string[];
    anyOf?: any[];
    title: string;
    description?: string;
    enum?: (string | null)[];
    items?: { type: string };
    minimum?: number;
    maximum?: number;
};

export type TemplateSchema = {
    type: "object";
    title?: string;
    description?: string;
    properties: Record<string, FieldSchema>;
    required?: string[];
};
