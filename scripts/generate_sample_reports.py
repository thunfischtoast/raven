"""
Generate sample radiology reports and push them to the RAVEN API.

Usage:
    uv run python scripts/generate_sample_reports.py [OPTIONS]

Options:
    --api-url       API base URL (default: http://127.0.0.1:8000)
    --lang          Report language: "de" or "en" (default: de)
    --count         Number of reports to generate (default: 10)
    --no-templates  Skip creating templates
    --no-strategies Skip registering prompting strategies
"""

import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import httpx

# ---------------------------------------------------------------------------
# Sample report templates – German
# ---------------------------------------------------------------------------
REPORTS_DE: dict[str, list[str]] = {
    "CT": [
        (
            "Klinische Angabe: V.a. Pneumonie.\n\n"
            "Technik: CT Thorax nativ und mit KM.\n\n"
            "Befund:\n"
            "Beidseitige milchglasartige Verdichtungen in den Unterlappen, rechts betont. "
            "Kein Pleuraerguss. Kein Pneumothorax. Mediastinale Lymphknoten unauffällig. "
            "Herz normal konfiguriert, kein Perikarderguss.\n\n"
            "Beurteilung:\n"
            "Befund vereinbar mit einer beidseitigen Pneumonie, rechts betont."
        ),
        (
            "Klinische Angabe: Staging bei bekanntem Bronchialkarzinom.\n\n"
            "Technik: CT Thorax/Abdomen mit KM.\n\n"
            "Befund:\n"
            "Bekannte zentrale Raumforderung im rechten Oberlappen, ca. 3,2 x 2,8 cm, "
            "größenprogredient im Vergleich zur Voruntersuchung. Vergrößerte mediastinale "
            "Lymphknoten (subcarinal 1,5 cm). Leber, Milz und Nebennieren unauffällig. "
            "Keine ossären Filiae im Scanbereich.\n\n"
            "Beurteilung:\n"
            "Progredientes Bronchialkarzinom rechter Oberlappen mit mediastinaler Lymphadenopathie. "
            "Kein Hinweis auf Fernmetastasen im Scanbereich."
        ),
        (
            "Klinische Angabe: Akuter Bauchschmerz, V.a. Appendizitis.\n\n"
            "Technik: CT Abdomen/Becken mit KM.\n\n"
            "Befund:\n"
            "Appendix vermiformis auf 12 mm verdickt, wandverdickt mit umgebender Fettgewebsimbibierung. "
            "Kein freies Gas. Geringe freie Flüssigkeit im Douglas-Raum. "
            "Leber, Milz, Pankreas und Nieren unauffällig.\n\n"
            "Beurteilung:\n"
            "Befund vereinbar mit akuter Appendizitis ohne Hinweis auf Perforation."
        ),
        (
            "Klinische Angabe: Hämaturie, Ausschluss Urolithiasis.\n\n"
            "Technik: CT Abdomen nativ.\n\n"
            "Befund:\n"
            "3 mm großer Konkrement im distalen rechten Ureter mit leichter Aufstauung "
            "des rechten Nierenbeckenkelchsystems (Grad I). Linke Niere unauffällig. "
            "Harnblase normal gefüllt, unauffällig.\n\n"
            "Beurteilung:\n"
            "Distaler Ureterstein rechts mit milder Harnstauung Grad I."
        ),
    ],
    "MRI": [
        (
            "Klinische Angabe: Knieschmerzen nach Sportverletzung.\n\n"
            "Technik: MRT linkes Kniegelenk.\n\n"
            "Befund:\n"
            "Komplette Ruptur des vorderen Kreuzbandes. Innenmeniskushinterhornriss Grad III "
            "nach Stoller. Moderate Gelenkergussbildung. Knochen-Bone-Bruise am lateralen "
            "Femurkondylus und am posterolateralen Tibiaplateau. Kollateralbänder intakt.\n\n"
            "Beurteilung:\n"
            "VKB-Ruptur mit Innenmeniskusriss und typischem Bone-Bruise-Muster."
        ),
        (
            "Klinische Angabe: Rezidivierende Kopfschmerzen, Ausschluss intrakranielle Pathologie.\n\n"
            "Technik: MRT Schädel nativ und mit KM.\n\n"
            "Befund:\n"
            "Hirnparenchym regelrecht. Keine Raumforderung, keine Diffusionsstörung. "
            "Ventrikelsystem und äußere Liquorräume unauffällig. Keine pathologische "
            "Kontrastmittelaufnahme. Nasennebenhöhlen: Schleimhautschwellung in der "
            "rechten Kieferhöhle.\n\n"
            "Beurteilung:\n"
            "Unauffälliges kranielles MRT. Nebenbefund: Sinusitis maxillaris rechts."
        ),
        (
            "Klinische Angabe: LWS-Syndrom mit Ausstrahlung ins linke Bein.\n\n"
            "Technik: MRT der Lendenwirbelsäule.\n\n"
            "Befund:\n"
            "Breitbasige Bandscheibenprotrusion L4/L5 mit linksseitig betonter foraminaler "
            "Einengung und Kontakt zur Nervenwurzel L5 links. Mediane Bandscheibenprotrusion "
            "L5/S1 ohne relevante Neuroforamenstenose. Conus medullaris unauffällig, "
            "endet in Höhe LWK 1.\n\n"
            "Beurteilung:\n"
            "Bandscheibenprotrusion L4/L5 mit foraminaler Einengung links, vereinbar "
            "mit der klinischen Symptomatik."
        ),
    ],
    "XRay": [
        (
            "Klinische Angabe: Husten und Fieber seit 3 Tagen.\n\n"
            "Technik: Röntgen-Thorax in 2 Ebenen.\n\n"
            "Befund:\n"
            "Herz normal groß. Fleckige Verdichtung im rechten Unterfeld, "
            "vereinbar mit pneumonischem Infiltrat. Kein Pleuraerguss. "
            "Kein Pneumothorax. Hili unauffällig.\n\n"
            "Beurteilung:\n"
            "Lobärpneumonie im rechten Unterlappen."
        ),
        (
            "Klinische Angabe: Sturz auf die linke Hand.\n\n"
            "Technik: Röntgen linkes Handgelenk in 2 Ebenen.\n\n"
            "Befund:\n"
            "Nicht dislozierte distale Radiusfraktur mit dorsaler Abkippung (Colles-Fraktur). "
            "Ulna intakt. Karpalknochen unauffällig. Keine Luxation.\n\n"
            "Beurteilung:\n"
            "Distale Radiusfraktur links (Colles-Typ) ohne Dislokation."
        ),
        (
            "Klinische Angabe: Dyspnoe, Ausschluss Stauung.\n\n"
            "Technik: Röntgen-Thorax p.a.\n\n"
            "Befund:\n"
            "Herz gering vergrößert (Herz-Thorax-Quotient 0,55). Gestaute Oberlappenvenen. "
            "Geringe bilaterale Pleuraergüsse. Kerley-B-Linien beidseits basal. "
            "Kein pneumonisches Infiltrat.\n\n"
            "Beurteilung:\n"
            "Leichte kardiale Stauung mit kleinen Pleuraergüssen beidseits."
        ),
    ],
}

# ---------------------------------------------------------------------------
# Sample report templates – English
# ---------------------------------------------------------------------------
REPORTS_EN: dict[str, list[str]] = {
    "CT": [
        (
            "Clinical indication: Suspected pneumonia.\n\n"
            "Technique: CT chest with and without contrast.\n\n"
            "Findings:\n"
            "Bilateral ground-glass opacities in the lower lobes, more prominent on the right. "
            "No pleural effusion. No pneumothorax. Mediastinal lymph nodes are unremarkable. "
            "Heart is normal in size and configuration. No pericardial effusion.\n\n"
            "Impression:\n"
            "Findings consistent with bilateral pneumonia, right-sided predominance."
        ),
        (
            "Clinical indication: Staging of known lung carcinoma.\n\n"
            "Technique: CT chest/abdomen with IV contrast.\n\n"
            "Findings:\n"
            "Known central mass in the right upper lobe measuring 3.2 x 2.8 cm, increased "
            "in size compared to prior exam. Enlarged mediastinal lymph nodes (subcarinal 1.5 cm). "
            "Liver, spleen and adrenal glands unremarkable. No osseous metastases in scan range.\n\n"
            "Impression:\n"
            "Progressive right upper lobe lung carcinoma with mediastinal lymphadenopathy. "
            "No evidence of distant metastases within the scan range."
        ),
        (
            "Clinical indication: Acute abdominal pain, rule out appendicitis.\n\n"
            "Technique: CT abdomen/pelvis with IV contrast.\n\n"
            "Findings:\n"
            "The appendix is dilated to 12 mm with wall thickening and surrounding fat stranding. "
            "No free air. Small amount of free fluid in the cul-de-sac. "
            "Liver, spleen, pancreas and kidneys are unremarkable.\n\n"
            "Impression:\n"
            "Findings consistent with acute appendicitis without evidence of perforation."
        ),
        (
            "Clinical indication: Hematuria, rule out urolithiasis.\n\n"
            "Technique: CT abdomen without contrast.\n\n"
            "Findings:\n"
            "3 mm calculus in the distal right ureter with mild right-sided hydronephrosis (grade I). "
            "Left kidney unremarkable. Urinary bladder normally distended and unremarkable.\n\n"
            "Impression:\n"
            "Distal right ureteral calculus with mild grade I hydronephrosis."
        ),
    ],
    "MRI": [
        (
            "Clinical indication: Knee pain after sports injury.\n\n"
            "Technique: MRI left knee without contrast.\n\n"
            "Findings:\n"
            "Complete tear of the anterior cruciate ligament. Grade III tear of the medial meniscus "
            "posterior horn. Moderate joint effusion. Bone marrow edema (bone bruise) at the "
            "lateral femoral condyle and posterolateral tibial plateau. Collateral ligaments intact.\n\n"
            "Impression:\n"
            "ACL rupture with medial meniscus tear and typical bone bruise pattern."
        ),
        (
            "Clinical indication: Recurrent headaches, rule out intracranial pathology.\n\n"
            "Technique: MRI brain with and without contrast.\n\n"
            "Findings:\n"
            "Brain parenchyma is normal. No mass lesion, no restricted diffusion. "
            "Ventricular system and external CSF spaces are unremarkable. No abnormal "
            "contrast enhancement. Paranasal sinuses: mucosal thickening in the right "
            "maxillary sinus.\n\n"
            "Impression:\n"
            "Unremarkable brain MRI. Incidental finding: right maxillary sinusitis."
        ),
        (
            "Clinical indication: Low back pain with left leg radiculopathy.\n\n"
            "Technique: MRI lumbar spine without contrast.\n\n"
            "Findings:\n"
            "Broad-based disc protrusion at L4/L5 with left-sided foraminal narrowing "
            "and contact with the left L5 nerve root. Median disc protrusion at L5/S1 "
            "without significant foraminal stenosis. Conus medullaris is normal, "
            "terminating at the L1 level.\n\n"
            "Impression:\n"
            "L4/L5 disc protrusion with left foraminal narrowing, correlating with "
            "clinical symptoms."
        ),
    ],
    "XRay": [
        (
            "Clinical indication: Cough and fever for 3 days.\n\n"
            "Technique: Chest X-ray PA and lateral.\n\n"
            "Findings:\n"
            "Heart is normal in size. Patchy opacity in the right lower zone consistent "
            "with pneumonic infiltrate. No pleural effusion. No pneumothorax. "
            "Hila are unremarkable.\n\n"
            "Impression:\n"
            "Right lower lobe pneumonia."
        ),
        (
            "Clinical indication: Fall on left hand.\n\n"
            "Technique: X-ray left wrist AP and lateral.\n\n"
            "Findings:\n"
            "Non-displaced distal radius fracture with dorsal angulation (Colles fracture). "
            "Ulna is intact. Carpal bones are unremarkable. No dislocation.\n\n"
            "Impression:\n"
            "Non-displaced distal radius fracture (Colles type), left wrist."
        ),
        (
            "Clinical indication: Dyspnea, rule out congestive heart failure.\n\n"
            "Technique: Chest X-ray PA.\n\n"
            "Findings:\n"
            "Heart is mildly enlarged (cardiothoracic ratio 0.55). Upper lobe pulmonary "
            "venous distension. Small bilateral pleural effusions. Kerley B lines at "
            "both lung bases. No pneumonic infiltrate.\n\n"
            "Impression:\n"
            "Mild congestive heart failure with small bilateral pleural effusions."
        ),
    ],
}

# ---------------------------------------------------------------------------
# Template schemas per modality
# ---------------------------------------------------------------------------

def _field(title: str, type: str = "string", **extra) -> dict:
    """Build a nullable field schema matching the frontend's anyOf convention."""
    base: dict = {"type": type, **extra}
    return {"anyOf": [base, {"type": "null"}], "title": title}


TEMPLATE_SCHEMAS: dict[str, dict] = {
    "CT": {
        "name": "CT Basic",
        "model_schema": {
            "type": "object",
            "title": "CT Basic Template",
            "description": "Basic extraction template for CT reports",
            "properties": {
                "clinical_indication": _field("Clinical Indication"),
                "technique": _field("Technique"),
                "findings": _field("Findings"),
                "impression": _field("Impression"),
                "pathology_present": _field("Pathology Present", "boolean"),
                "contrast_used": _field("Contrast Used", "boolean"),
                "urgency": _field("Urgency", "string",
                                  enum=["routine", "urgent", "emergency"]),
            },
        },
    },
    "MRI": {
        "name": "MRI Basic",
        "model_schema": {
            "type": "object",
            "title": "MRI Basic Template",
            "description": "Basic extraction template for MRI reports",
            "properties": {
                "clinical_indication": _field("Clinical Indication"),
                "technique": _field("Technique"),
                "body_region": _field("Body Region"),
                "findings": _field("Findings"),
                "impression": _field("Impression"),
                "pathology_present": _field("Pathology Present", "boolean"),
                "contrast_used": _field("Contrast Used", "boolean"),
            },
        },
    },
    "XRay": {
        "name": "XRay Basic",
        "model_schema": {
            "type": "object",
            "title": "X-Ray Basic Template",
            "description": "Basic extraction template for X-Ray reports",
            "properties": {
                "clinical_indication": _field("Clinical Indication"),
                "technique": _field("Technique"),
                "findings": _field("Findings"),
                "impression": _field("Impression"),
                "pathology_present": _field("Pathology Present", "boolean"),
                "fracture_present": _field("Fracture Present", "boolean"),
            },
        },
    },
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
MODALITIES = ["CT", "MRI", "XRay"]

# Patient ID pools (pseudonymised)
PATIENT_IDS = [
    "PAT-001", "PAT-002", "PAT-003", "PAT-004", "PAT-005",
    "PAT-006", "PAT-007", "PAT-008", "PAT-009", "PAT-010",
    "PAT-011", "PAT-012", "PAT-013", "PAT-014", "PAT-015",
]


def build_reports(lang: str, count: int) -> list[dict]:
    """Build a list of report dicts ready for the API."""
    pool = REPORTS_DE if lang == "de" else REPORTS_EN

    # Flatten all templates into (modality, text) pairs
    all_templates = [(mod, text) for mod in MODALITIES for text in pool[mod]]
    random.shuffle(all_templates)

    reports: list[dict] = []
    base_date = datetime.now() - timedelta(days=count)

    for i in range(count):
        modality, text = all_templates[i % len(all_templates)]
        # When we cycle past the template pool, append a copy index to keep text unique
        cycle = i // len(all_templates)
        if cycle > 0:
            text = f"{text}\n\n[Copy {cycle}]"
        report_date = base_date + timedelta(days=i, hours=random.randint(7, 17))
        reports.append(
            {
                "text": text,
                "patient_id": random.choice(PATIENT_IDS),
                "date": report_date.isoformat(),
                "modality": modality,
                "report_number_day": random.randint(1, 5),
            }
        )
    return reports


def push_templates(api_url: str) -> None:
    """POST one template per modality to the API, skipping existing ones."""
    with httpx.Client(timeout=30) as client:
        existing = {t["name"] for t in client.get(f"{api_url}/templates/").json()}
        for modality, payload in TEMPLATE_SCHEMAS.items():
            if payload["name"] in existing:
                print(f"  Skipped (already exists) name={payload['name']}")
                continue
            resp = client.post(f"{api_url}/template/", json=payload)
            if resp.status_code == 200:
                created = resp.json()
                print(f"  Created template id={created['id']} "
                      f"name={payload['name']}")
            else:
                print(f"  FAILED ({resp.status_code}): {resp.text}")


def push_reports(api_url: str, reports: list[dict]) -> None:
    """POST each report to the API."""
    url = f"{api_url}/reports/"
    with httpx.Client(timeout=30) as client:
        for i, report in enumerate(reports, 1):
            resp = client.post(url, json=report)
            if resp.status_code == 200:
                created = resp.json()
                print(f"[{i}/{len(reports)}] Created report id={created['id']} "
                      f"modality={report['modality']} patient={report['patient_id']}")
            elif resp.status_code == 409:
                print(f"[{i}/{len(reports)}] Skipped (duplicate hash) "
                      f"modality={report['modality']} patient={report['patient_id']}")
            else:
                print(f"[{i}/{len(reports)}] FAILED ({resp.status_code}): {resp.text}")


def push_strategies(api_url: str) -> None:
    """Register all prompting strategy files from backend/promptingStrategy/ via the API."""
    strategy_dir = Path(__file__).resolve().parent.parent / "raven-backend" / "raven_backend" / "promptingStrategy"
    strategy_files = sorted(
        f.stem for f in strategy_dir.glob("*.py") if f.name != "__init__.py"
    )
    if not strategy_files:
        print("  No strategy files found.")
        return

    with httpx.Client(timeout=30) as client:
        existing = {s["filename"] for s in client.get(f"{api_url}/promptingstrategy/").json()}
        for filename in strategy_files:
            if filename in existing:
                print(f"  Skipped (already exists) filename={filename}")
                continue
            resp = client.post(f"{api_url}/promptingstrategy/", json={"filename": filename})
            if resp.status_code == 200:
                created = resp.json()
                print(f"  Created strategy id={created['id']} filename={filename}")
            else:
                print(f"  FAILED ({resp.status_code}): {resp.text}")


def main():
    parser = argparse.ArgumentParser(description="Generate sample radiology reports for RAVEN")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="API base URL")
    parser.add_argument("--lang", choices=["de", "en"], default="de", help="Report language")
    parser.add_argument("--count", type=int, default=10, help="Number of reports to generate")
    parser.add_argument("--no-templates", action="store_true",
                        help="Skip creating templates")
    parser.add_argument("--no-strategies", action="store_true",
                        help="Skip registering prompting strategies")
    args = parser.parse_args()

    if not args.no_templates:
        print(f"Creating templates → {args.api_url}")
        push_templates(args.api_url)

    if not args.no_strategies:
        print(f"Registering prompting strategies → {args.api_url}")
        push_strategies(args.api_url)

    print(f"Generating {args.count} {args.lang.upper()} reports → {args.api_url}")
    reports = build_reports(args.lang, args.count)
    push_reports(args.api_url, reports)
    print("Done.")


if __name__ == "__main__":
    main()
