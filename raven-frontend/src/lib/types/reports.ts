export interface ReportTextCollection {
    id: number;
    name: string;
    is_public: boolean;
    created_at: string;
    updated_at: string;
    reports?: ReportText[];
}

export interface ReportText {
    id: number;
    text: string;
    hash: string;
    patient_id: string | null;
    date: string;
    modality: string | null;
    report_number_day: number;
    collections?: ReportTextCollection[];
}
