interface FHIRQuestionnaireItem {
    linkId: string;
    text: string;
    type: string;
    required?: boolean;
    answerOption?: Array<{
        valueCoding?: {
            code: string;
            display: string;
        };
        valueString?: string;
        valueInteger?: number;
    }>;
}

interface FHIRQuestionnaire {
    resourceType: string;
    title?: string;
    description?: string;
    item?: FHIRQuestionnaireItem[];
}

export function convertFHIRToPydantic(fhirQuestionnaire: FHIRQuestionnaire): any {
    const schema: any = {
        title: fhirQuestionnaire.title || "FHIR Questionnaire",
        description: fhirQuestionnaire.description || "",
        type: "object",
        properties: {},
        required: [],
    };

    if (fhirQuestionnaire.item) {
        fhirQuestionnaire.item.forEach((item) => {
            const property: any = {
                title: item.text,
                description: item.text,
            };

            switch (item.type) {
                case "string":
                    property.type = "string";
                    break;
                case "integer":
                    property.type = "integer";
                    break;
                case "choice":
                    property.type = "string";
                    if (item.answerOption) {
                        property.enum = item.answerOption.map(
                            (opt) =>
                                opt.valueCoding?.code ||
                                opt.valueString ||
                                opt.valueInteger?.toString() ||
                                "",
                        );
                    }
                    break;
                default:
                    property.type = "string";
            }

            if (item.required) {
                schema.required.push(item.linkId);
            }

            schema.properties[item.linkId] = property;
        });
    }

    return schema;
}
