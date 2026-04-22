import { render, screen } from "@testing-library/svelte";
import { describe, expect, it } from "vitest";
import RatingItemDenyPopup from "./RatingItemDenyPopup.svelte";

const EXPECTED_LABELS = [
    "Erroneous",
    "Missing",
    "Incomplete",
    "Overabundant",
    "Incorrect Summary",
    "Incorrect field",
    "Answer correct, but wrong source",
    "Syntax error (e.g. spelling)",
    "Field was not requested",
    "Not supported by source",
    "Other",
];

describe("RatingItemDenyPopup", () => {
    it("renders all 11 hardcoded deny reasons as options", () => {
        render(RatingItemDenyPopup, {
            props: {
                key: "diagnosis",
                value: "pneumonia",
                ratingId: 1,
                showDenyPopup: true,
                addRatingItem: () => {},
                reportId: 1,
                templateId: 1,
                templateSchema: null,
            },
        });

        for (const label of EXPECTED_LABELS) {
            expect(screen.getByText(label)).toBeInTheDocument();
        }
    });
});
