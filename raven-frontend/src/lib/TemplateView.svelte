<script lang="ts">
    import { onMount } from "svelte";
    import Modal from "./components/Modal.svelte";
    import SingleFieldEditor from "./components/SingleFieldEditor.svelte";
    import {
        type TemplateMetadata,
        type Field,
        type TemplateSchema,
        type FieldSchema,
    } from "./types/templateEditor.svelte";
    import { generateUid } from "./utils/uidUtils.svelte";
    import {
        loadTemplates,
        createTemplate,
        deleteTemplate,
        getTemplates,
        getLoading,
        getError,
        setError,
        importFHIRQuestionnaire,
        setEditorSchemaPreview,
        type CreateTemplatePayload,
    } from "./stores/templateStore.svelte";

    onMount(() => {
        loadTemplates();
    });

    // Template editor state
    let editorFieldData: Field[] = $state([]);
    let editorMetadata: TemplateMetadata = $state({
        name: "",
        title: "",
        description: "",
    });

    let templates = $derived(getTemplates());
    let loading = $derived(getLoading());
    let error = $derived(getError());

    let selectedTemplate: any = $state(null);
    let templateToDelete: number | null = $state(null);
    let showCreateForm = $state(false);
    let showImportModal = $state(false);
    let showEditor = $state(false);
    let newTemplate: CreateTemplatePayload = $state({
        name: "",
        model_schema: "",
    });
    let importData = $state({
        name: "",
        fhirJson: "",
    });
    let addSourceFields = $state(false);

    async function handleSubmit(event: SubmitEvent) {
        try {
            event.preventDefault();

            await createTemplate({
                name: newTemplate.name,
                model_schema: JSON.parse(newTemplate.model_schema),
            });
            // Reset form
            newTemplate = {
                name: "",
                model_schema: "",
            };
            showCreateForm = false;
        } catch (e) {
            setError(e instanceof Error ? e.message : "Invalid JSON schema");
        }
    }

    function addField() {
        editorFieldData = [
            ...editorFieldData,
            {
                name: "",
                key: "",
                type: "string",
            },
        ];
    }

    function removeField(index: number) {
        const newFields = [...editorFieldData];
        newFields.splice(index, 1);
        editorFieldData = newFields;
    }

    function generateSchema(): TemplateSchema {
        const properties: Record<string, FieldSchema> = {};

        for (const field of editorFieldData) {
            const baseType =
                field.type === "int"
                    ? "integer"
                    : field.type === "bool"
                      ? "boolean"
                      : field.type === "list"
                        ? "array"
                        : field.type === "literal"
                          ? "string"
                          : field.type;

            const baseSchema: any = {
                type: baseType,
            };

            if (field.type === "literal") {
                baseSchema.enum = field.values || [];
            } else if (field.type === "list") {
                baseSchema.items = { type: "string" };
            } else if (field.type === "int" || field.type === "float") {
                if (field.min !== undefined) {
                    baseSchema.minimum = field.min;
                }
                if (field.max !== undefined) {
                    baseSchema.maximum = field.max;
                }
            }

            const fieldSchema: FieldSchema = {
                anyOf: [baseSchema, { type: "null" }],
                title: field.name,
            };

            properties[field.key] = fieldSchema;

            // Add source field if checkbox is checked
            if (addSourceFields) {
                const sourceFieldSchema: FieldSchema = {
                    anyOf: [{ type: "string" }, { type: "null" }],
                    title: `Source for ${field.name}`,
                };
                properties[`${field.key}__source`] = sourceFieldSchema;
            }
        }

        return {
            type: "object",
            title: editorMetadata.title,
            description: editorMetadata.description,
            properties,
        };
    }

    function editorSubmit() {
        try {
            const schema = generateSchema();
            setEditorSchemaPreview(schema);
            createTemplate({
                name: editorMetadata.name,
                model_schema: schema,
            });
            showEditor = false;
            editorFieldData = [];
            editorMetadata = { name: "", title: "", description: "" };
            addSourceFields = false;
        } catch (e) {
            setError(e instanceof Error ? e.message : "Template creation failed");
        }
    }

    function viewTemplate(template: any) {
        selectedTemplate = template;
    }

    function createReadableSchema(template: any): string {
        if (!template) return "";

        let readable = "";

        if (template.title) {
            readable += `Titel: ${template.title}\n`;
        }

        if (template.description) {
            readable += `Beschreibung: ${template.description}\n`;
        }

        if (template.type === "object" && template.properties) {
            readable += "\nEigenschaften:\n";
            for (const [key, prop] of Object.entries(template.properties)) {
                const property = prop as any;
                readable += `\n${key}:\n`;
                readable += `  Typ: ${property.type}\n`;
                if (property.description) {
                    readable += `  Beschreibung: ${property.description}\n`;
                }
                if (property.enum) {
                    readable += `  Mögliche Werte: ${property.enum.join(", ")}\n`;
                }
                if (property.minimum !== undefined) {
                    readable += `  Minimum: ${property.minimum}\n`;
                }
                if (property.maximum !== undefined) {
                    readable += `  Maximum: ${property.maximum}\n`;
                }
                if (property.required) {
                    readable += `  Erforderlich: Ja\n`;
                }
            }
        }

        return readable;
    }

    function editTemplateInEditor(template: any) {
        // Reset editor state
        editorFieldData = [];
        editorMetadata = {
            name: "",
            title: template.title || "",
            description: template.description || "",
        };

        // Convert schema properties back to editor fields
        if (template.type === "object" && template.properties) {
            for (const [key, prop] of Object.entries(template.properties)) {
                const property = prop as any;

                // Extract the base type from anyOf structure
                let baseType = "string";
                let values: string[] = [];
                let min: number | undefined;
                let max: number | undefined;

                if (property.anyOf && Array.isArray(property.anyOf)) {
                    const nonNullOption = property.anyOf.find(
                        (option: any) => option.type !== "null",
                    );
                    if (nonNullOption) {
                        if (nonNullOption.type === "integer") {
                            baseType = "int";
                        } else if (nonNullOption.type === "boolean") {
                            baseType = "bool";
                        } else if (nonNullOption.type === "array") {
                            baseType = "list";
                        } else if (nonNullOption.type === "string" && nonNullOption.enum) {
                            baseType = "literal";
                            values = nonNullOption.enum;
                        } else if (nonNullOption.type === "number") {
                            baseType = "float";
                        } else {
                            baseType = nonNullOption.type;
                        }

                        min = nonNullOption.minimum;
                        max = nonNullOption.maximum;
                    }
                }

                const field: Field = {
                    name: property.title || key,
                    key: key,
                    type: baseType as any,
                };

                if (baseType === "literal") {
                    field.values = values;
                }
                if (min !== undefined) {
                    field.min = min;
                }
                if (max !== undefined) {
                    field.max = max;
                }

                editorFieldData.push(field);
            }
        }

        // Close template view and open editor
        selectedTemplate = null;
        showEditor = true;
    }
</script>

<div class="uk-container">
    <div class="uk-margin">
        <div class="uk-button-group">
            <button
                class="uk-button uk-button-primary"
                onclick={() => (showCreateForm = !showCreateForm)}
                style="margin-right: 5px;"
            >
                {showCreateForm ? "Abort" : "Create new template"}
            </button>
            <button
                class="uk-button uk-button-secondary"
                onclick={() => (showImportModal = true)}
                style="margin-right: 5px;"
            >
                Import FHIR questionnaire
            </button>
            <button
                class="uk-button uk-button-secondary"
                onclick={() => {
                    showEditor = true;
                    editorFieldData = [];
                    editorMetadata = { name: "", title: "", description: "" };
                    addSourceFields = false;
                }}
            >
                Create Template Editor
            </button>
        </div>
    </div>

    {#if showEditor}
        <div class="uk-card uk-card-default uk-card-body uk-margin">
            <h3>Template Editor</h3>
            <form
                onsubmit={(e) => {
                    e.preventDefault();
                    editorSubmit();
                }}
            >
                <div class="uk-margin">
                    <label class="uk-form-label">Template Name *</label>
                    <div class="uk-form-controls">
                        <input
                            class="uk-input"
                            type="text"
                            bind:value={editorMetadata.name}
                            placeholder="Unique identifier name"
                            required
                        />
                    </div>
                </div>

                <div class="uk-margin">
                    <label class="uk-form-label">Title</label>
                    <div class="uk-form-controls">
                        <input
                            class="uk-input"
                            type="text"
                            bind:value={editorMetadata.title}
                            placeholder="Template title"
                        />
                    </div>
                </div>

                <div class="uk-margin">
                    <label class="uk-form-label">Description</label>
                    <div class="uk-form-controls">
                        <textarea
                            class="uk-textarea"
                            bind:value={editorMetadata.description}
                            placeholder="Template description"
                        ></textarea>
                    </div>
                </div>

                <h4>Fields</h4>
                {#each editorFieldData as field, i}
                    <SingleFieldEditor {field} index={i} {removeField} />
                {/each}

                <button
                    type="button"
                    class="uk-button uk-button-default uk-margin"
                    onclick={() => addField()}
                >
                    Add Field
                </button>

                <div class="uk-margin">
                    <h4>JSON Preview</h4>
                    <pre class="uk-background-muted uk-padding-small">
                        <code>{JSON.stringify(generateSchema(), null, 2)}</code></pre>
                </div>

                <div class="uk-margin">
                    <label>
                        <input class="uk-checkbox" type="checkbox" bind:checked={addSourceFields} />
                        Add source fields
                    </label>
                </div>

                <div class="uk-flex">
                    <button
                        type="button"
                        class="uk-button uk-button-default"
                        onclick={() => (showEditor = false)}
                    >
                        Cancel
                    </button>
                    <button type="submit" class="uk-button uk-button-primary uk-margin-left">
                        Create Template
                    </button>
                </div>
            </form>
        </div>
    {:else if showCreateForm}
        <form class="uk-form-stacked uk-margin-large" onsubmit={handleSubmit}>
            <div class="uk-margin">
                <label class="uk-form-label" for="template-name">Name</label>
                <div class="uk-form-controls">
                    <input
                        class="uk-input"
                        id="template-name"
                        type="text"
                        bind:value={newTemplate.name}
                        required
                    />
                </div>
            </div>

            <div class="uk-margin">
                <label class="uk-form-label" for="template-schema">Schema JSON</label>
                <div class="uk-form-controls">
                    <textarea
                        class="uk-textarea"
                        id="template-schema"
                        rows="10"
                        bind:value={newTemplate.model_schema}
                        required
                    ></textarea>
                </div>
            </div>

            <button class="uk-button uk-button-primary" type="submit"> Create template </button>
        </form>
    {/if}
    {#if loading}
        <div class="uk-flex uk-flex-center">
            <div uk-spinner></div>
        </div>
    {:else if error}
        <div class="uk-alert-danger" uk-alert>
            <p>{error}</p>
        </div>
    {:else}
        <table class="uk-table uk-table-divider uk-table-hover">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Created on</th>
                    <th>Updated on</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {#each templates as template}
                    <tr>
                        <td>{template.id}</td>
                        <td>{template.name}</td>
                        <td>{new Date(template.created_at).toLocaleString("de-DE")}</td>
                        <td>{new Date(template.updated_at).toLocaleString("de-DE")}</td>
                        <td>
                            <div class="uk-button-group">
                                <button
                                    class="uk-button uk-button-primary uk-button-small"
                                    onclick={() => viewTemplate(template.schema_model_json)}
                                    style="margin-right: 5px;"
                                >
                                    Show template
                                </button>
                                <button
                                    class="uk-button uk-button-danger uk-button-small"
                                    onclick={() => (templateToDelete = template.id)}
                                >
                                    Delete
                                </button>
                            </div>
                        </td>
                    </tr>
                {/each}
            </tbody>
        </table>
    {/if}

    {#if selectedTemplate}
        <div class="uk-margin-top">
            <div class="uk-flex uk-flex-middle uk-flex-between">
                <h3 class="uk-margin-remove">Template</h3>
                <button
                    class="uk-button uk-button-secondary uk-button-small"
                    onclick={() => editTemplateInEditor(selectedTemplate)}
                >
                    Edit in Editor
                </button>
            </div>
            <div class="uk-flex uk-flex-middle uk-margin-top">
                <div class="uk-flex-1 uk-flex uk-flex-middle uk-flex-around">
                    <h4 class="uk-margin-remove">Raw JSON Schema</h4>
                    <h4 class="uk-margin-remove">Readable version</h4>
                </div>
            </div>
            <div class="uk-flex uk-flex-stretch">
                <pre
                    class="uk-background-muted uk-padding-small uk-margin-small-right uk-width-1-2"><code
                        >{JSON.stringify(selectedTemplate, null, 2)}</code
                    ></pre>
                <pre
                    class="uk-background-muted uk-padding-small uk-margin-small-left uk-width-1-2"><code
                        >{createReadableSchema(selectedTemplate)}</code
                    ></pre>
            </div>
        </div>
    {/if}

    <Modal
        title="Delete template"
        isOpen={templateToDelete !== null}
        onClose={() => (templateToDelete = null)}
        onConfirm={() => {
            if (templateToDelete !== null) {
                deleteTemplate(templateToDelete);
                templateToDelete = null;
            }
        }}
        confirmText="Löschen"
        cancelText="Abbrechen"
    >
        <p>Are you sure that you want to delete this template?</p>
    </Modal>

    <Modal
        title="Import FHIR questionnaire"
        isOpen={showImportModal}
        onClose={() => {
            showImportModal = false;
            importData = { name: "", fhirJson: "" };
        }}
        onConfirm={async () => {
            try {
                const fhirData = JSON.parse(importData.fhirJson);
                await importFHIRQuestionnaire(importData.name, fhirData);
                showImportModal = false;
                importData = { name: "", fhirJson: "" };
            } catch (e) {
                setError(e instanceof Error ? e.message : "Invalid FHIR JSON");
            }
        }}
        confirmText="Importieren"
        cancelText="Abbrechen"
        confirmButtonClass="uk-button-primary"
    >
        <div class="uk-margin">
            <label class="uk-form-label" for="import-name">Template name</label>
            <div class="uk-form-controls">
                <input
                    class="uk-input"
                    id="import-name"
                    type="text"
                    bind:value={importData.name}
                    required
                />
            </div>
        </div>

        <div class="uk-margin">
            <label class="uk-form-label" for="fhir-json">FHIR questionnaire JSON</label>
            <div class="uk-form-controls">
                <textarea
                    class="uk-textarea"
                    id="fhir-json"
                    rows="10"
                    bind:value={importData.fhirJson}
                    required
                ></textarea>
            </div>
        </div>
    </Modal>
</div>
