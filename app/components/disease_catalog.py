"""Reusable medical education catalog and SVG icons for the 8 predicted women's health conditions.

Educational content only — clearly separated from AI-assisted risk predictions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class ResearchUpdate:
    title: str
    source: str
    published: str
    summary: str
    url: str


@dataclass(frozen=True)
class ConditionInfo:
    key: str
    card_title: str
    display_title: str
    clinical_name: str
    backend_key: str
    card_subtitle: str
    overview: str
    key_facts: List[Tuple[str, str]]
    about_what: str
    about_body_impact: str
    about_note: str
    causes_factors: List[str]
    common_symptoms: List[str]
    warning_signs: List[str]
    symptom_variation_note: str
    complications: List[str]
    complications_note: str
    diagnosis_methods: List[str]
    ai_vs_diagnosis_note: str
    lifestyle_management: List[str]
    medical_management: List[str]
    when_to_consult: List[str]
    key_takeaway: str
    research_updates: List[ResearchUpdate]
    icon_svg: str


def _svg_wrap(inner: str) -> str:
    return (
        '<svg viewBox="0 0 64 64" width="52" height="52" fill="none" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<defs>'
        '<linearGradient id="hhLav" x1="8" y1="8" x2="56" y2="56" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#9333EA"/>'
        '<stop offset="100%" stop-color="#6D28D9"/>'
        '</linearGradient>'
        '<linearGradient id="hhSoft" x1="8" y1="8" x2="56" y2="56" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#F3E8FF"/>'
        '<stop offset="100%" stop-color="#DDD6FE"/>'
        '</linearGradient>'
        '</defs>'
        f'{inner}'
        '</svg>'
    )


_ICONS: Dict[str, str] = {
    "pmos": _svg_wrap(
        '<path d="M18 22C13 18 8 21 9 27C10 31 15 31 18 27" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M46 22C51 18 56 21 55 27C54 31 49 31 46 27" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<circle cx="14" cy="27" r="4.5" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2"/>'
        '<circle cx="50" cy="27" r="4.5" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2"/>'
        '<path d="M22 22C25 19 39 19 42 22L38 41C37 45 35 48 32 48C29 48 27 45 26 41L22 22Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4" stroke-linejoin="round"/>'
        '<circle cx="12.5" cy="26" r="1.2" fill="#7C3AED"/>'
        '<circle cx="15.5" cy="28" r="1.2" fill="#7C3AED"/>'
        '<circle cx="48.5" cy="26" r="1.2" fill="#7C3AED"/>'
        '<circle cx="51.5" cy="28" r="1.2" fill="#7C3AED"/>'
    ),
    "thyroid": _svg_wrap(
        '<path d="M32 14V50" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M31 28C26 20 15 17 14 27C13 35 18 46 25 45C29 44 30 39 31 35Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4" stroke-linejoin="round"/>'
        '<path d="M33 28C38 20 49 17 50 27C51 35 46 46 39 45C35 44 34 39 33 35Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4" stroke-linejoin="round"/>'
        '<path d="M27 32H37" stroke="url(#hhLav)" stroke-width="2.6" stroke-linecap="round"/>'
    ),
    "fibroid": _svg_wrap(
        '<path d="M16 20C11 18 8 22 10 27" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M48 20C53 18 56 22 54 27" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M20 21C25 18 39 18 44 21L39 41C38 46 35 50 32 50C29 50 26 46 25 41L20 21Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4" stroke-linejoin="round"/>'
        '<circle cx="29" cy="28" r="4" fill="#C084FC" stroke="#6D28D9" stroke-width="1.8"/>'
        '<circle cx="37" cy="34" r="3" fill="#A855F7" stroke="#6D28D9" stroke-width="1.8"/>'
    ),
    "diabetes": _svg_wrap(
        '<rect x="20" y="10" width="24" height="36" rx="6" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4"/>'
        '<rect x="24" y="15" width="16" height="12" rx="3" fill="#FFFFFF" stroke="url(#hhLav)" stroke-width="1.8"/>'
        '<path d="M27 22L30 19L33 23L37 18" stroke="#7C3AED" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="32" cy="35" r="3.5" fill="url(#hhLav)"/>'
        '<path d="M32 46V54" stroke="url(#hhLav)" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M29 52H35" stroke="url(#hhLav)" stroke-width="2" stroke-linecap="round"/>'
    ),
    "endometriosis": _svg_wrap(
        '<path d="M15 22C10 19 7 23 9 28" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M49 22C54 19 57 23 55 28" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<path d="M21 22C26 19 38 19 43 22L38 41C37 46 35 49 32 49C29 49 27 46 26 41L21 22Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4"/>'
        '<circle cx="14" cy="28" r="3.5" fill="#F3E8FF" stroke="url(#hhLav)" stroke-width="2"/>'
        '<circle cx="50" cy="28" r="3.5" fill="#F3E8FF" stroke="url(#hhLav)" stroke-width="2"/>'
        '<circle cx="32" cy="32" r="2.2" fill="#9333EA"/>'
        '<circle cx="24" cy="38" r="2" fill="#9333EA"/>'
        '<circle cx="43" cy="35" r="2" fill="#9333EA"/>'
    ),
    "pms": _svg_wrap(
        '<path d="M22 48V42C17 39 15 33 16 26C17 18 24 13 32 13C40 13 46 19 46 27C46 31 44 35 42 38L44 43L39 44V49" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M34 19L28 29H34L30 38L39 27H33L36 19Z" fill="url(#hhLav)"/>'
    ),
    "prolactin": _svg_wrap(
        '<circle cx="32" cy="22" r="6" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4"/>'
        '<circle cx="20" cy="40" r="5" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4"/>'
        '<circle cx="44" cy="40" r="5" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.4"/>'
        '<path d="M29 27L23 36M35 27L41 36M25 40H39" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<circle cx="32" cy="22" r="2" fill="#7C3AED"/>'
    ),
    "cholesterol": _svg_wrap(
        '<path d="M32 12C32 12 17 28 17 39C17 47.3 23.7 54 32 54C40.3 54 47 47.3 47 39C47 28 32 12 32 12Z" fill="url(#hhSoft)" stroke="url(#hhLav)" stroke-width="2.5" stroke-linejoin="round"/>'
        '<path d="M25 40C25 44 28 47 32 47" stroke="url(#hhLav)" stroke-width="2.4" stroke-linecap="round"/>'
        '<circle cx="32" cy="34" r="3" fill="#9333EA" fill-opacity="0.35"/>'
    ),
}


CONDITIONS_ORDER: List[str] = [
    "pmos",
    "thyroid",
    "fibroid",
    "diabetes",
    "endometriosis",
    "pms",
    "prolactin",
    "cholesterol",
]


CONDITIONS_CATALOG: Dict[str, ConditionInfo] = {
    "pmos": ConditionInfo(
        key="pmos",
        card_title="PMOS",
        display_title="PMOS (Polycystic Metabolic Ovarian Syndrome)",
        clinical_name="Polycystic Metabolic Ovarian Syndrome (PMOS)",
        backend_key="PCOS",
        card_subtitle="Ovarian, androgen & metabolic hormone balance",
        overview=(
            "PMOS (Polycystic Metabolic Ovarian Syndrome) is a hormonal and metabolic disorder in women, "
            "characterized by irregular menstrual cycles, excess androgen activity, and metabolic imbalances."
        ),
        key_facts=[
            ("~8–13%", "Women affected worldwide in reproductive years"),
            ("15–45 years", "Most common reproductive age range"),
            ("Hormonal + Metabolic", "Often linked with insulin & androgen pathways"),
        ],
        about_what=(
            "PMOS (Polycystic Metabolic Ovarian Syndrome) is a multi-system endocrine condition involving how "
            "the ovaries, pituitary gland, and metabolic hormones communicate across the menstrual cycle."
        ),
        about_body_impact=(
            "Elevated androgen signaling and insulin resistance can slow or interrupt normal follicle maturation, "
            "leading to infrequent or unpredictable ovulation, skin or hair changes, and altered metabolic regulation."
        ),
        about_note=(
            "Early awareness of cycle patterns alongside metabolic indicators supports timely clinical care."
        ),
        causes_factors=[
            "Insulin resistance and compensatory higher insulin levels that stimulate ovarian androgen production",
            "Hormonal signaling shifts between LH (luteinizing hormone), FSH, and ovarian follicles",
            "Genetic predisposition and family history of PMOS or type 2 diabetes",
            "Adiposity, chronic stress, and sleep disruption, which can amplify metabolic-hormonal strain",
        ],
        common_symptoms=[
            "Irregular, infrequent, or missed menstrual periods",
            "Acne, oily skin, or excess facial/body hair (hirsutism)",
            "Weight gain (especially around the abdomen) or scalp hair thinning",
            "Fatigue or difficulty conceiving due to irregular ovulation",
        ],
        warning_signs=[
            "Going several months without menstrual bleeding (amenorrhea)",
            "Very heavy bleeding after long gaps between periods",
            "Signs of elevated blood sugar such as persistent thirst or darkened skin patches (acanthosis nigricans)",
        ],
        symptom_variation_note=(
            "Symptoms vary widely—some individuals have lean body weight with cycle irregularity, while others "
            "primarily experience metabolic or skin symptoms."
        ),
        complications=[
            "Higher long-term likelihood of impaired glucose tolerance or type 2 diabetes",
            "Dyslipidemia (elevated triglycerides or LDL cholesterol) and cardiovascular risk factors",
            "Endometrial thickening if menstrual shedding occurs very infrequently",
            "Ovulatory subfertility, mood strain, or sleep apnea in some individuals",
        ],
        complications_note=(
            "Early recognition and steady metabolic and cycle monitoring significantly reduce long-term complications."
        ),
        diagnosis_methods=[
            "Clinical history reviewing menstrual cycle regularity and signs of androgen excess",
            "Blood tests including total/free testosterone, DHEA-S, LH/FSH, TSH, prolactin, and glucose/lipid panels",
            "Pelvic ultrasound (or AMH assessment in adults per international clinical guidelines) to evaluate ovarian morphology",
            "Exclusion of conditions with overlapping symptoms (such as thyroid disease or hyperprolactinemia)",
        ],
        ai_vs_diagnosis_note=(
            "AI risk predictions estimate pattern similarity from tabular and imaging features and do NOT diagnose PMOS. "
            "Diagnosis requires clinical evaluation by a licensed healthcare provider."
        ),
        lifestyle_management=[
            "Balanced nutrition emphasizing high-fiber whole foods, lean protein, and steady glycemic load",
            "Regular aerobic and resistance physical activity to improve insulin sensitivity",
            "Consistent sleep routines and stress-reduction practices",
        ],
        medical_management=[
            "Hormonal cycle regulation options (discussed with a clinician based on fertility goals)",
            "Insulin-sensitizing or anti-androgen medical options when clinically indicated",
            "Ovulation-supportive care for individuals actively planning pregnancy",
        ],
        when_to_consult=[
            "Menstrual cycles consistently shorter than 21 days, longer than 35 days, or absent for 3+ months",
            "Progressive acne, unwanted hair growth, or difficulty conceiving",
            "Unexplained fatigue or signs of blood sugar imbalance",
        ],
        key_takeaway=(
            "PMOS connects reproductive hormones with metabolic health. Early cycle tracking, balanced lifestyle habits, "
            "and timely clinical testing help prevent long-term metabolic and fertility complications."
        ),
        research_updates=[
            ResearchUpdate(
                title="2023 International Evidence-Based Guideline for Assessment & Management (PMID: 37580861)",
                source="PubMed · International Guideline Network",
                published="2023",
                summary=(
                    "Updates global diagnostic pathways, recognizes AMH as an alternative to ultrasound in adults "
                    "for assessing ovarian morphology, and expands guidance on mental health and metabolic screening."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/37580861/",
            ),
            ResearchUpdate(
                title="WHO Reproductive & Ovarian Endocrine Disorder Fact Sheet",
                source="World Health Organization (WHO)",
                published="Reference Resource",
                summary=(
                    "Reviews global prevalence (~10%–13% of reproductive-age women), chronic metabolic links, "
                    "and the importance of timely diagnosis and multidisciplinary care."
                ),
                url="https://www.who.int/news-room/fact-sheets/detail/polycystic-ovary-syndrome",
            ),
            ResearchUpdate(
                title="NIH NICHD — Ovarian Endocrine & Metabolic Research Topic",
                source="NIH · NICHD",
                published="Reference Resource",
                summary=(
                    "Summarizes NIH-supported research on genetic/metabolic mechanisms, insulin resistance, "
                    "and evidence-based symptom management."
                ),
                url="https://www.nichd.nih.gov/health/topics/pcos",
            ),
        ],
        icon_svg=_ICONS["pmos"],
    ),
    "thyroid": ConditionInfo(
        key="thyroid",
        card_title="Thyroid",
        display_title="Thyroid Disorders (Hypothyroidism & Hyperthyroidism)",
        clinical_name="Thyroid Dysfunction",
        backend_key="Thyroid",
        card_subtitle="Metabolic pace, energy & cycle regularity",
        overview=(
            "Conditions in which the butterfly-shaped thyroid gland produces too little (hypothyroidism) "
            "or too much (hyperthyroidism) thyroid hormone, affecting metabolism, energy, and menstrual cycles."
        ),
        key_facts=[
            ("5–8x Higher", "More common in women than in men"),
            ("TSH + Free T4", "Primary blood tests used in clinical screening"),
            ("Cycle & Energy", "Directly regulates metabolic pace and ovulation"),
        ],
        about_what=(
            "The thyroid gland sits at the base of the neck and releases hormones (T4 and T3) regulated by "
            "pituitary TSH (thyroid-stimulating hormone)."
        ),
        about_body_impact=(
            "Thyroid hormones set the pace for cellular metabolism, heart rate, body temperature, mood, and "
            "ovarian hormone signaling. Even mild shifts can disrupt ovulation and menstrual flow."
        ),
        about_note=(
            "Women are significantly more likely than men to experience autoimmune thyroid conditions such as Hashimoto's thyroiditis."
        ),
        causes_factors=[
            "Autoimmune thyroid conditions (Hashimoto's thyroiditis or Graves' disease)",
            "Dietary iodine deficiency or excess",
            "Postpartum thyroid inflammation (postpartum thyroiditis)",
            "Family history of thyroid or autoimmune disorders, prior neck radiation, or certain medications",
        ],
        common_symptoms=[
            "Underactive (hypothyroid): persistent fatigue, cold sensitivity, weight gain, dry skin, heavier or irregular periods",
            "Overactive (hyperthyroid): palpitations, anxiety, heat intolerance, unintentional weight loss, lighter or skipped periods",
            "Brain fog, hair thinning, or mood changes",
        ],
        warning_signs=[
            "Noticeable swelling at the base of the neck (goiter) or trouble swallowing",
            "Rapid or irregular heartbeat, chest discomfort, or marked shortness of breath",
            "Severe unexplained exhaustion or significant sudden weight shifts",
        ],
        symptom_variation_note=(
            "Thyroid symptoms often develop gradually and overlap with stress, anemia, or perimenopause, "
            "so blood testing is essential for clarity."
        ),
        complications=[
            "Ovulatory dysfunction, subfertility, or pregnancy complications if left untreated",
            "Elevated LDL cholesterol and cardiovascular strain in prolonged hypothyroidism",
            "Bone mineral loss or heart rhythm concerns (atrial fibrillation) in untreated hyperthyroidism",
        ],
        complications_note=(
            "With routine monitoring and appropriate medical management, most people with thyroid conditions lead completely normal lives."
        ),
        diagnosis_methods=[
            "Serum TSH (Thyroid-Stimulating Hormone) as the primary screening blood test",
            "Free T4 (and sometimes Free T3) blood tests to distinguish overt vs. subclinical dysfunction",
            "Thyroid antibody testing (e.g., TPO antibodies) and thyroid ultrasound when nodules or enlargement are suspected",
        ],
        ai_vs_diagnosis_note=(
            "AI predictions reflect patterns in TSH, fatigue, and symptom scores in your dataset—not a laboratory diagnosis. "
            "Only standard blood panels interpreted by a clinician confirm thyroid status."
        ),
        lifestyle_management=[
            "Balanced nutrition with adequate iodine and selenium from whole foods (avoiding unguided high-dose supplements)",
            "Consistent sleep hygiene and moderate physical activity tailored to energy levels",
            "Tracking menstrual changes and fatigue patterns to share at medical visits",
        ],
        medical_management=[
            "Thyroid hormone replacement (such as levothyroxine) when clinically indicated for hypothyroidism",
            "Antithyroid therapies or specialist endocrinology care for hyperthyroidism",
            "Periodic TSH follow-up checks, especially before or during pregnancy",
        ],
        when_to_consult=[
            "Persistent unexplained fatigue, cold/heat intolerance, or heart palpitations",
            "Irregular menstrual cycles paired with sudden weight or mood shifts",
            "Planning pregnancy or experiencing symptoms postpartum",
        ],
        key_takeaway=(
            "Thyroid hormones influence nearly every metabolic and reproductive process. A simple TSH and Free T4 blood test "
            "guided by a clinician can clarify unexplained fatigue or cycle changes early."
        ),
        research_updates=[
            ResearchUpdate(
                title="Hypothyroidism — Health Information Hub",
                source="NIH · NIDDK",
                published="Reference Resource",
                summary=(
                    "Details symptoms, autoimmune causes, TSH/T4 diagnostic thresholds, and evidence-based "
                    "monitoring principles including pregnancy-specific considerations."
                ),
                url="https://www.niddk.nih.gov/health-information/endocrine-diseases/hypothyroidism",
            ),
            ResearchUpdate(
                title="Thyroid Disease & Women's Health Clinical Literature",
                source="PubMed · National Library of Medicine",
                published="Peer-Reviewed Index",
                summary=(
                    "Curated clinical reviews examining primary hypothyroidism diagnosis, age-appropriate TSH reference "
                    "ranges, and reproductive impacts in women."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/?term=hypothyroidism+primary+care+review+women",
            ),
        ],
        icon_svg=_ICONS["thyroid"],
    ),
    "fibroid": ConditionInfo(
        key="fibroid",
        card_title="Fibroid",
        display_title="Uterine Fibroids (Leiomyomas)",
        clinical_name="Uterine Leiomyomas",
        backend_key="Fibroid",
        card_subtitle="Benign uterine muscle growths & bleeding health",
        overview=(
            "Noncancerous (benign) smooth-muscle growths that develop in or on the muscular wall of the uterus, "
            "varying widely in size, number, and symptom impact."
        ),
        key_facts=[
            ("Benign Growths", "Overwhelmingly noncancerous uterine smooth-muscle tumors"),
            ("30–50 years", "Peak reproductive years when symptoms are most common"),
            ("Pelvic Ultrasound", "Standard first-line clinical imaging assessment"),
        ],
        about_what=(
            "Uterine fibroids (leiomyomas) are among the most common benign pelvic growths in women of reproductive age. "
            "Many fibroids remain small and asymptomatic."
        ),
        about_body_impact=(
            "Depending on their size and location (submucosal, intramural, or subserosal), fibroids can alter "
            "the uterine lining surface area or press on nearby pelvic organs like the bladder."
        ),
        about_note=(
            "Fibroids are hormone-responsive (estrogen and progesterone) and frequently shrink naturally after menopause."
        ),
        causes_factors=[
            "Sensitivity to cyclic estrogen and progesterone stimulation",
            "Genetic predispositions and family history of uterine fibroids",
            "Early onset of menstruation, higher BMI, and certain demographic/ancestry risk patterns",
            "Vitamin D insufficiency has been investigated as a potential contributing factor",
        ],
        common_symptoms=[
            "Heavy or prolonged menstrual bleeding (sometimes with blood clots)",
            "Pelvic pressure, fullness, or lower abdominal/back aching",
            "Frequent urination or difficulty emptying the bladder",
            "Menstrual cramping or pain during intercourse",
        ],
        warning_signs=[
            "Soaking through pads or tampons every hour for multiple consecutive hours",
            "Dizziness, shortness of breath, or extreme fatigue (potential signs of iron-deficiency anemia)",
            "Sudden, severe pelvic pain",
        ],
        symptom_variation_note=(
            "Many people with fibroids have no symptoms at all and discover them incidentally during routine pelvic imaging."
        ),
        complications=[
            "Iron-deficiency anemia from persistent heavy menstrual blood loss",
            "Pelvic discomfort or bladder/bowel pressure from larger fibroids",
            "In select locations (such as submucosal fibroids), potential impact on fertility or pregnancy course",
        ],
        complications_note=(
            "Fibroids are overwhelmingly benign and manageable with tailored conservative, procedural, or uterine-sparing options."
        ),
        diagnosis_methods=[
            "Pelvic examination to assess uterine size and contour",
            "Pelvic ultrasound (transabdominal or transvaginal) as the standard first-line imaging evaluation",
            "Pelvic MRI or saline-infusion sonohysterography when detailed mapping is needed",
            "Complete blood count (CBC) and ferritin tests to check for anemia",
        ],
        ai_vs_diagnosis_note=(
            "AI tabular scores and experimental ultrasound classifiers are educational decision-support tools only "
            "and cannot confirm or rule out uterine fibroids without clinical imaging review."
        ),
        lifestyle_management=[
            "Tracking menstrual flow volume, pad/tampon frequency, and pain patterns",
            "Iron-rich nutrition (and clinician-guided iron evaluation if heavy bleeding occurs)",
            "Regular gentle movement and pelvic comfort measures",
        ],
        medical_management=[
            "Watchful waiting for small, asymptomatic fibroids",
            "Non-hormonal or hormonal options to reduce heavy menstrual bleeding",
            "Minimally invasive uterine-sparing procedures (e.g., uterine artery embolization) or surgical options (myomectomy/hysterectomy) discussed with a gynecologist",
        ],
        when_to_consult=[
            "Heavy bleeding that interferes with daily life or causes fatigue/dizziness",
            "Persistent pelvic pressure, bloating, or urinary frequency",
            "Questions about fibroids when planning pregnancy",
        ],
        key_takeaway=(
            "Uterine fibroids are benign and very treatable. Paying attention to heavy bleeding or pelvic pressure "
            "allows early imaging evaluation and protects against iron-deficiency anemia."
        ),
        research_updates=[
            ResearchUpdate(
                title="Uterine Fibroids — Stewart EA & Laughlin-Tommaso SK",
                source="PubMed · New England Journal of Medicine",
                published="2024 (PMID: 39504521)",
                summary=(
                    "Contemporary clinical review summarizing fibroid biology, diagnostic imaging, oral GnRH antagonist "
                    "combination therapies, and individualized uterine-sparing procedures."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/39504521/",
            ),
            ResearchUpdate(
                title="Management of Symptomatic Uterine Leiomyomas: ACOG Practice Bulletin No. 228",
                source="PubMed · Obstet Gynecol",
                published="2021 (PMID: 34011888)",
                summary=(
                    "Evidence-based clinical practice bulletin outlining medical, interventional radiology, and surgical "
                    "pathways aligned to patient symptoms and fertility preferences."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/34011888/",
            ),
            ResearchUpdate(
                title="Uterine Fibroids — Health Topics",
                source="NIH · NICHD",
                published="Reference Resource",
                summary=(
                    "Overview of fibroid types, hormonal drivers, common symptoms, and ongoing NIH research initiatives."
                ),
                url="https://www.nichd.nih.gov/health/topics/uterine",
            ),
        ],
        icon_svg=_ICONS["fibroid"],
    ),
    "diabetes": ConditionInfo(
        key="diabetes",
        card_title="Diabetes",
        display_title="Diabetes & Glycemic Risk (Type 2 & Prediabetes)",
        clinical_name="Diabetes Mellitus / Glycemic Dysregulation",
        backend_key="Diabetes",
        card_subtitle="Blood glucose regulation & insulin sensitivity",
        overview=(
            "A metabolic condition involving elevated blood glucose levels due to insulin resistance, reduced "
            "insulin production, or both, with distinct intersections with women's hormonal health."
        ),
        key_facts=[
            ("Often Silent Early", "Prediabetes frequently develops without noticeable symptoms"),
            ("HbA1c + Fasting", "Standard clinical blood tests for glucose evaluation"),
            ("Hormone Overlap", "Closely linked with PMOS & gestational history"),
        ],
        about_what=(
            "Insulin helps cells absorb glucose from the bloodstream for energy. When cells respond poorly to "
            "insulin (insulin resistance) or insulin output cannot keep pace, blood sugar rises over time."
        ),
        about_body_impact=(
            "Elevated glucose gradually stresses blood vessels, nerves, kidneys, and reproductive hormone pathways—"
            "for example, insulin resistance frequently overlaps with PMOS and gestational diabetes history."
        ),
        about_note=(
            "Prediabetes and early type 2 diabetes often cause subtle or no symptoms, making routine screening valuable."
        ),
        causes_factors=[
            "Insulin resistance linked to visceral adiposity, sedentary routines, or genetics",
            "History of gestational diabetes (diabetes during pregnancy) or PMOS",
            "Chronic high stress and inadequate sleep, which elevate cortisol and glucose",
            "Co-occurring elevated triglycerides/cholesterol and family history of diabetes",
        ],
        common_symptoms=[
            "Often silent in early prediabetes or mild type 2 diabetes",
            "Increased thirst and more frequent urination",
            "Unusual fatigue, blurred vision, or slow-healing minor cuts",
            "Recurrent yeast infections or urinary tract infections in women",
        ],
        warning_signs=[
            "Rapid unexplained weight loss, extreme thirst, nausea, or confusion (seek prompt medical evaluation)",
            "Numbness or tingling in feet or hands",
            "Sudden vision changes",
        ],
        symptom_variation_note=(
            "Many adults have elevated glucose for years without noticeable symptoms; laboratory screening detects risk earliest."
        ),
        complications=[
            "Increased risk of cardiovascular disease (heart disease and stroke) over time",
            "Microvascular effects involving eyes (retinopathy), kidneys (nephropathy), and nerves (neuropathy)",
            "Higher pregnancy-related risks if glucose is not well managed preconceptionally",
        ],
        complications_note=(
            "Early lifestyle interventions and standard medical monitoring strongly protect long-term heart, kidney, and nerve health."
        ),
        diagnosis_methods=[
            "Fasting plasma glucose blood test",
            "Hemoglobin A1c (HbA1c) reflecting average blood glucose over ~2–3 months",
            "Oral glucose tolerance test (OGTT), commonly used in pregnancy or subtle insulin-resistance workups",
        ],
        ai_vs_diagnosis_note=(
            "AI predictions combine glucose, BMI, cholesterol, and stress inputs as a risk-screening estimate only. "
            "Confirmed diagnosis requires standardized clinical lab tests."
        ),
        lifestyle_management=[
            "Balanced meals rich in non-starchy vegetables, fiber, legumes, healthy fats, and lean proteins",
            "Regular physical activity (brisk walking plus strength training) to boost muscle glucose uptake",
            "Prioritizing 7–9 hours of sleep and sustainable stress management",
        ],
        medical_management=[
            "Structured diabetes prevention or nutrition counseling programs",
            "Evidence-based glucose-lowering medications when prescribed by a clinician",
            "Routine monitoring of HbA1c, blood pressure, lipids, and kidney/eye health",
        ],
        when_to_consult=[
            "Elevated fasting glucose or HbA1c on routine bloodwork",
            "Prior gestational diabetes, PMOS, or strong family history needing periodic screening",
            "Persistent thirst, frequent urination, recurrent infections, or unexplained fatigue",
        ],
        key_takeaway=(
            "Early glycemic shifts are often silent yet highly responsive to nutrition, movement, and routine screening. "
            "Discuss HbA1c or fasting glucose testing with a clinician if you have metabolic or hormonal risk factors."
        ),
        research_updates=[
            ResearchUpdate(
                title="Diabetes and Women — Public Health & Clinical Guidance",
                source="Centers for Disease Control and Prevention (CDC)",
                published="Reference Resource",
                summary=(
                    "Outlines women-specific considerations including cardiovascular risk, reproductive health, "
                    "recurrent infections, and preconception glucose planning."
                ),
                url="https://www.cdc.gov/diabetes/about/diabetes-and-women.html",
            ),
            ResearchUpdate(
                title="Summary of Revisions: Standards of Care in Diabetes—2024",
                source="PubMed · American Diabetes Association",
                published="Jan 2024 (PMID: 38078579)",
                summary=(
                    "Annual ADA clinical updates covering screening thresholds, cardiorenal protection, "
                    "and individualized metabolic care across the lifespan."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/38078579/",
            ),
        ],
        icon_svg=_ICONS["diabetes"],
    ),
    "endometriosis": ConditionInfo(
        key="endometriosis",
        card_title="Endometriosis",
        display_title="Endometriosis",
        clinical_name="Endometriosis",
        backend_key="Endometriosis",
        card_subtitle="Pelvic inflammation, cycle pain & tissue growth",
        overview=(
            "A chronic inflammatory condition in which tissue similar to the lining of the uterus grows outside "
            "the uterine cavity, commonly on the ovaries, fallopian tubes, or pelvic peritoneum."
        ),
        key_facts=[
            ("~10% (~190M)", "Reproductive-age women affected globally (WHO)"),
            ("Pain ≠ Size", "Symptom intensity varies widely across individuals"),
            ("Ultrasound / MRI", "Modern imaging supports earlier non-invasive workup"),
        ],
        about_what=(
            "Endometriosis-like tissue responds to monthly hormonal fluctuations, triggering localized inflammation, "
            "pain sensitivity, and sometimes scar tissue (adhesions) or ovarian cysts (endometriomas)."
        ),
        about_body_impact=(
            "Ongoing pelvic inflammation can cause severe menstrual cramping, chronic pelvic pain outside menstruation, "
            "fatigue, bowel or bladder discomfort during periods, and fertility challenges for some individuals."
        ),
        about_note=(
            "WHO estimates endometriosis affects roughly 10% (around 190 million) of reproductive-age women and girls globally."
        ),
        causes_factors=[
            "Multifactorial mechanisms involving immune/inflammatory signaling and estrogen-driven lesion growth",
            "Genetic and family predisposition (higher likelihood when a first-degree relative is affected)",
            "Retrograde menstruation and cellular metaplasia hypotheses studied in reproductive biology",
            "Earlier menarche or shorter menstrual cycles have been associated in epidemiologic studies",
        ],
        common_symptoms=[
            "Severe menstrual cramps (dysmenorrhea) that worsen over time or limit daily activities",
            "Chronic lower abdominal, pelvic, or lower back pain",
            "Pain during or after sexual intercourse, urination, or bowel movements (especially during periods)",
            "Persistent fatigue, bloating ('endo belly'), or difficulty conceiving",
        ],
        warning_signs=[
            "Sudden, intense, one-sided pelvic pain (which could signal an ovarian cyst complication)",
            "Pain severe enough to cause missed school, work, or fainting",
            "Rectal bleeding or blood in urine cyclical with menstruation",
        ],
        symptom_variation_note=(
            "Pain severity does not always match lesion size—someone with mild lesions may have intense pain, "
            "while another person may have minimal pain."
        ),
        complications=[
            "Chronic pelvic pain and central pain sensitization if left unaddressed",
            "Pelvic adhesions or ovarian endometriomas",
            "Subfertility in a subset of patients (though many conceive naturally or with support)",
            "Emotional fatigue, anxiety, or reduced quality of life due to delayed recognition",
        ],
        complications_note=(
            "Earlier recognition and multidisciplinary care help preserve comfort, function, and reproductive choices."
        ),
        diagnosis_methods=[
            "Detailed symptom and pelvic pain history plus physical examination",
            "Targeted transvaginal ultrasound or pelvic MRI to evaluate deep lesions or ovarian endometriomas",
            "Diagnostic laparoscopy when imaging is inconclusive and confirmation/treatment is needed (recent guidelines no longer require surgery before starting initial medical symptom management)",
        ],
        ai_vs_diagnosis_note=(
            "AI risk estimates evaluate cramp scores, cycle irregularity, and fatigue patterns—they cannot visualize "
            "endometrial lesions or replace specialist gynecologic assessment."
        ),
        lifestyle_management=[
            "Keeping a symptom and cycle pain diary to document triggers and patterns for your doctor",
            "Heat therapy, gentle mobility/pelvic floor physical therapy, and anti-inflammatory eating habits",
            "Stress-supportive sleep and pacing strategies during flare days",
        ],
        medical_management=[
            "Pain-relief strategies and hormonal therapies to suppress cyclic lesion stimulation",
            "Targeted minimally invasive surgical excision/ablation when indicated",
            "Multidisciplinary pain management or fertility counseling tailored to individual goals",
        ],
        when_to_consult=[
            "Period pain that regularly disrupts work, school, or sleep despite standard OTC relief",
            "Pain with intercourse, bowel movements, or urination around menstruation",
            "Difficulty conceiving alongside pelvic pain symptoms",
        ],
        key_takeaway=(
            "Severe, life-disrupting period pain should never be dismissed as normal. Tracking pain patterns and seeking "
            "gynecologic evaluation early opens doors to effective symptom and fertility support."
        ),
        research_updates=[
            ResearchUpdate(
                title="Endometriosis — WHO Fact Sheet",
                source="World Health Organization (WHO)",
                published="Reference Resource",
                summary=(
                    "Reviews global burden (~10% of reproductive-age women), symptom spectrum, diagnostic delays, "
                    "and multidisciplinary symptom-management approaches."
                ),
                url="https://www.who.int/news-room/fact-sheets/detail/endometriosis",
            ),
            ResearchUpdate(
                title="ESHRE Guideline: Endometriosis",
                source="PubMed · Human Reproduction Open (ESHRE)",
                published="2022 (PMID: 35284891)",
                summary=(
                    "Updated European clinical guideline shifting toward non-invasive ultrasound/MRI imaging pathways "
                    "before laparoscopy and expanding medical and fertility recommendations."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/35284891/",
            ),
            ResearchUpdate(
                title="Endometriosis — Health Topics",
                source="NIH · NICHD",
                published="Reference Resource",
                summary=(
                    "Covers NICHD research into non-invasive biomarkers, inflammatory pathways, and pain treatments."
                ),
                url="https://www.nichd.nih.gov/health/topics/endometriosis",
            ),
        ],
        icon_svg=_ICONS["endometriosis"],
    ),
    "pms": ConditionInfo(
        key="pms",
        card_title="PMS",
        display_title="PMS (Premenstrual Syndrome & PMDD Awareness)",
        clinical_name="Premenstrual Syndrome",
        backend_key="PMS",
        card_subtitle="Luteal mood, sleep & premenstrual symptom shifts",
        overview=(
            "A pattern of physical, emotional, and behavioral symptoms that arise during the luteal phase "
            "(1–2 weeks before menstruation) and resolve soon after bleeding begins."
        ),
        key_facts=[
            ("Luteal Window", "Occurs 1–2 weeks before bleeding and eases after onset"),
            ("3%–8% PMDD", "Severe clinical mood subtype requiring dedicated support"),
            ("2-Cycle Log", "Prospective symptom tracking guides clinical assessment"),
        ],
        about_what=(
            "Premenstrual Syndrome (PMS) reflects heightened brain and body sensitivity to normal post-ovulation "
            "shifts in estrogen, progesterone, and neurotransmitters like serotonin."
        ),
        about_body_impact=(
            "During the late luteal phase, neurochemical sensitivity can temporarily alter mood stability, fluid "
            "balance, breast tissue sensitivity, sleep quality, and appetite."
        ),
        about_note=(
            "A smaller subset (~3%–8%) experience PMDD (Premenstrual Dysphoric Disorder), a more severe clinical "
            "mood condition requiring dedicated medical support."
        ),
        causes_factors=[
            "Normal luteal-phase fluctuations in progesterone and estrogen metabolites",
            "Sensitivity of serotonin and GABA brain signaling pathways",
            "Amplifying factors such as chronic psychological stress and insufficient sleep",
            "High sodium, caffeine, or alcohol intake worsening bloating or tension in sensitive individuals",
        ],
        common_symptoms=[
            "Irritability, mood swings, sadness, or feeling overwhelmed before a period",
            "Bloating, breast tenderness, headaches, or mild muscle/joint aches",
            "Fatigue, sleep disturbance, or carbohydrate/sweet cravings",
        ],
        warning_signs=[
            "Severe depression, hopelessness, panic, or intense anger before periods that disrupts relationships or work (possible PMDD)",
            "Symptoms that persist throughout the entire month rather than easing after menstruation starts",
            "Thoughts of self-harm—seek immediate professional support",
        ],
        symptom_variation_note=(
            "Symptoms differ from person to person and can even vary from cycle to cycle depending on stress and sleep."
        ),
        complications=[
            "Recurrent disruption to work, academics, sleep, and interpersonal well-being",
            "Worsening of underlying anxiety or mood conditions during the premenstrual window",
            "Unrecognized PMDD if severe mood symptoms are dismissed as routine PMS",
        ],
        complications_note=(
            "Tracking symptoms across two cycles often reveals clear patterns that respond well to targeted care."
        ),
        diagnosis_methods=[
            "Prospective daily symptom tracking across at least 2 menstrual cycles to confirm luteal timing",
            "Reviewing symptom severity and resolution within days after menstrual flow begins",
            "Ruling out overlapping conditions such as thyroid imbalance, anemia, anxiety, or depression",
        ],
        ai_vs_diagnosis_note=(
            "AI scores combine PMS severity, stress, and sleep-deficit features to highlight luteal strain—they are "
            "not a clinical diagnosis of PMS or PMDD."
        ),
        lifestyle_management=[
            "Regular aerobic exercise to support endorphins, mood, and sleep quality",
            "Consistent sleep schedule and stress-management routines during the luteal phase",
            "Balanced meals with complex carbohydrates, reduced excess salt/caffeine, and hydration",
        ],
        medical_management=[
            "Cognitive behavioral strategies and evidence-based lifestyle interventions",
            "Clinician-guided medical options (such as SSRIs or hormonal cycle stabilization) when symptoms are severe or meet PMDD criteria",
            "Discussion with a clinician before starting supplements like calcium or vitamin B6",
        ],
        when_to_consult=[
            "Premenstrual mood or physical symptoms consistently interfere with daily responsibilities",
            "Lifestyle adjustments over 2–3 cycles have not eased symptoms",
            "Severe premenstrual mood drops suggesting possible PMDD",
        ],
        key_takeaway=(
            "Consistent symptom tracking across two cycles helps distinguish everyday PMS from treatable mood conditions "
            "like PMDD and empowers effective, personalized care."
        ),
        research_updates=[
            ResearchUpdate(
                title="Management of Premenstrual Disorders: ACOG Clinical Practice Guideline No. 7",
                source="PubMed · ACOG (Obstetrics & Gynecology)",
                published="Dec 2023 (PMID: 37973069)",
                summary=(
                    "Comprehensive GRADE-based guideline evaluating diagnostic symptom tracking, lifestyle/CBT measures, "
                    "SSRIs, and hormonal options for PMS and PMDD."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/37973069/",
            ),
            ResearchUpdate(
                title="Premenstrual Syndrome (PMS) — Women's Health Fact Sheet",
                source="U.S. Office on Women's Health (womenshealth.gov)",
                published="Reference Resource",
                summary=(
                    "Clear patient guide covering luteal-phase symptom patterns, PMS vs. PMDD distinctions, "
                    "and practical daily symptom-management strategies."
                ),
                url="https://www.womenshealth.gov/menstrual-cycle/premenstrual-syndrome",
            ),
        ],
        icon_svg=_ICONS["pms"],
    ),
    "prolactin": ConditionInfo(
        key="prolactin",
        card_title="Prolactin Disorder",
        display_title="Prolactin Disorder (Hyperprolactinemia)",
        clinical_name="Hyperprolactinemia / Prolactin Imbalance",
        backend_key="Prolactin Disorder",
        card_subtitle="Pituitary hormone signaling & ovulation balance",
        overview=(
            "A hormonal imbalance—most commonly elevated prolactin (hyperprolactinemia)—that can suppress "
            "reproductive hormone signaling and alter menstrual regularity or fertility."
        ),
        key_facts=[
            ("Pituitary Hormone", "Regulated primarily by hypothalamic dopamine signaling"),
            ("Serum Prolactin", "Diagnosed with repeat fasting morning blood testing"),
            ("Reversible Causes", "Medications & hypothyroidism are checked first"),
        ],
        about_what=(
            "Prolactin is produced by the pituitary gland. Its main physiological role is supporting lactation "
            "after childbirth, regulated by dopamine signaling."
        ),
        about_body_impact=(
            "When prolactin stays elevated outside pregnancy or breastfeeding, it can dampen GnRH, LH, and FSH "
            "release from the pituitary, leading to irregular or absent ovulation and lower estrogen."
        ),
        about_note=(
            "Mild temporary prolactin elevations can also occur from stress, recent exercise, sleep disruption, "
            "or certain medications."
        ),
        causes_factors=[
            "Benign pituitary microadenomas or macroadenomas (prolactinomas)",
            "Medications that affect dopamine signaling (certain antipsychotics, antidepressants, or anti-nausea agents)",
            "Underactive thyroid (hypothyroidism), which elevates TRH and secondarily raises prolactin",
            "Physiologic factors (pregnancy, breastfeeding, chest wall irritation, intense stress, or kidney/liver clearance changes)",
        ],
        common_symptoms=[
            "Irregular, infrequent, or absent menstrual periods (oligomenorrhea or amenorrhea)",
            "Unexpected milky breast discharge outside pregnancy/nursing (galactorrhea)",
            "Difficulty conceiving due to anovulation",
            "Vaginal dryness or reduced libido related to lower estrogen",
        ],
        warning_signs=[
            "New or worsening persistent headaches",
            "Changes in peripheral vision or blurred vision (urgent evaluation needed to assess pituitary pressure)",
            "Sudden cessation of periods alongside galactorrhea",
        ],
        symptom_variation_note=(
            "Mildly elevated prolactin may cause subtle luteal-phase shifts or irregular cycles with no breast discharge at all."
        ),
        complications=[
            "Suppressed ovulation and reduced fertility while prolactin remains elevated",
            "Lower estrogen over prolonged periods, which can gradually affect bone mineral density",
            "In larger pituitary adenomas, local headaches or visual-field pressure if unmonitored",
        ],
        complications_note=(
            "Most prolactin disorders are benign and respond very favorably to targeted endocrine evaluation and care."
        ),
        diagnosis_methods=[
            "Fasting morning serum prolactin blood test (often repeated if mildly elevated to rule out stress spikes or macroprolactin)",
            "Pregnancy test, TSH (thyroid) panel, and kidney/liver function review plus medication reconciliation",
            "Pituitary MRI when persistently elevated prolactin is not explained by medications or thyroid status",
        ],
        ai_vs_diagnosis_note=(
            "AI predictions reflect input prolactin, thyroid symptom, and stress features—they cannot distinguish "
            "transient physiological elevation from medication effects or pituitary causes."
        ),
        lifestyle_management=[
            "Avoiding chest-wall irritation or nipple stimulation prior to repeat lab draws as advised by a clinician",
            "Managing chronic stress and supporting consistent sleep",
            "Reviewing all prescription and over-the-counter medications/supplements with a healthcare provider",
        ],
        medical_management=[
            "Addressing reversible causes first (such as treating hypothyroidism or adjusting offending medications with a prescriber)",
            "Dopamine agonist therapies (e.g., cabergoline or bromocriptine) when prescribed by an endocrinologist",
            "Specialist monitoring of prolactin levels, bone health, or vision when indicated",
        ],
        when_to_consult=[
            "Unexpected breast milk-like discharge when not pregnant or breastfeeding",
            "Missed or irregular periods paired with difficulty conceiving",
            "Persistent headaches or any visual changes",
        ],
        key_takeaway=(
            "Prolactin imbalances are frequently benign and treatable once thyroid factors, medications, and pituitary "
            "levels are properly evaluated through blood tests."
        ),
        research_updates=[
            ResearchUpdate(
                title="Diagnosis and management of prolactin-secreting pituitary adenomas: a Pituitary Society international Consensus Statement",
                source="PubMed · Pituitary Society",
                published="2023 (PMID: 37670148)",
                summary=(
                    "Contemporary international consensus updating diagnostic testing, MRI strategies, "
                    "and dopamine agonist treatment and withdrawal protocols."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/37670148/",
            ),
            ResearchUpdate(
                title="Diagnosis and treatment of hyperprolactinemia: an Endocrine Society clinical practice guideline",
                source="PubMed · Endocrine Society",
                published="2011 (PMID: 21296991)",
                summary=(
                    "Foundational GRADE guideline detailing exclusion of secondary causes (thyroid, medications, "
                    "macroprolactin) and clinical management of hyperprolactinemia."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/21296991/",
            ),
            ResearchUpdate(
                title="Prolactinoma — Medical Encyclopedia & Overview",
                source="NIH · MedlinePlus",
                published="Reference Resource",
                summary=(
                    "Patient-friendly NIH summary explaining prolactinoma symptoms, hormone lab evaluation, and treatment outlook."
                ),
                url="https://medlineplus.gov/prolactinoma.html",
            ),
        ],
        icon_svg=_ICONS["prolactin"],
    ),
    "cholesterol": ConditionInfo(
        key="cholesterol",
        card_title="Cholesterol",
        display_title="Cholesterol & Lipid Health (Dyslipidemia)",
        clinical_name="Hyperlipidemia / Dyslipidemia",
        backend_key="Cholesterol",
        card_subtitle="Lipid profile, cardiometabolic & hormone links",
        overview=(
            "Imbalances in blood lipids—such as elevated LDL ('bad') cholesterol, elevated triglycerides, or low "
            "HDL cholesterol—which influence long-term cardiovascular and metabolic health."
        ),
        key_facts=[
            ("Symptomless", "Usually shows no outward symptoms—requires a lipid panel"),
            ("Hormone Link", "Cholesterol is a building block for steroid hormones"),
            ("Preventive Care", "Highly manageable with nutrition, activity & medical review"),
        ],
        about_what=(
            "Cholesterol is a waxy lipid the body uses to build cell membranes and steroid hormones (including "
            "estrogen and progesterone), but excess circulating atherogenic lipids can accumulate in artery walls."
        ),
        about_body_impact=(
            "Dyslipidemia commonly travels alongside insulin resistance, PMOS, hypothyroidism, and post-menopausal "
            "estrogen decline, making lipid monitoring an important part of preventive women's health."
        ),
        about_note=(
            "High cholesterol rarely causes day-to-day physical symptoms—routine blood lipid panels are how it is detected."
        ),
        causes_factors=[
            "Dietary patterns high in saturated/trans fats and refined carbohydrates",
            "Genetic factors (such as familial hypercholesterolemia)",
            "Associated metabolic or endocrine conditions: insulin resistance, diabetes, PMOS, or hypothyroidism",
            "Low physical activity, chronic stress, smoking, and age/menopausal transition shifts",
        ],
        common_symptoms=[
            "Usually completely asymptomatic—detected through a blood lipid panel",
            "In rare genetic severe elevations, cholesterol deposits near tendons or eyelids (xanthomas/xanthelasma)",
        ],
        warning_signs=[
            "Chest pressure, shortness of breath, jaw/arm discomfort, or sudden neurological symptoms require emergency care (possible cardiovascular event)",
            "Strong family history of early heart disease or stroke warrants earlier lipid screening",
        ],
        symptom_variation_note=(
            "Because elevated cholesterol does not cause pain or fatigue directly, relying on symptoms alone misses risk."
        ),
        complications=[
            "Gradual plaque buildup in arteries (atherosclerosis) over decades",
            "Increased long-term risk of coronary heart disease, heart attack, or stroke",
            "Very high triglycerides can increase the risk of acute pancreatitis",
        ],
        complications_note=(
            "Early detection and heart-healthy habits—combined with clinician-guided treatment when needed—markedly reduce cardiovascular risk."
        ),
        diagnosis_methods=[
            "Blood lipid panel measuring total cholesterol, LDL-C, HDL-C, non-HDL cholesterol, and triglycerides",
            "Screening for secondary contributors such as TSH (thyroid), fasting glucose/HbA1c, and kidney/liver function",
            "Overall 10-year cardiovascular risk assessment considering age, blood pressure, diabetes, and family history",
        ],
        ai_vs_diagnosis_note=(
            "AI lipid-burden estimates use total cholesterol, BMI, glucose, and stress context as screening cues only—not "
            "a substitute for a complete clinical lipid panel."
        ),
        lifestyle_management=[
            "Heart-healthy eating: soluble fiber (oats, legumes, fruits), vegetables, nuts, olive oil, and limiting saturated/trans fats",
            "Aiming for regular aerobic exercise (e.g., 150 minutes/week of moderate activity as cleared by a doctor)",
            "Avoiding tobacco and limiting excess added sugars (helpful for triglycerides)",
        ],
        medical_management=[
            "Shared decision-making with a clinician regarding overall cardiovascular risk",
            "Evidence-based lipid-lowering medications (such as statins or other therapies) when risk thresholds are met",
            "Treating underlying hypothyroidism or blood sugar imbalance when present",
        ],
        when_to_consult=[
            "Routine preventive screening (especially with PMOS, diabetes, thyroid issues, or family history of early heart disease)",
            "Prior lab results showing elevated LDL cholesterol or triglycerides",
            "Post-pregnancy gestational diabetes/hypertension follow-up or menopausal transition checkups",
        ],
        key_takeaway=(
            "Because high cholesterol has no day-to-day symptoms, routine lipid-panel screening alongside heart-healthy "
            "habits is one of the strongest investments in lifelong cardiometabolic health."
        ),
        research_updates=[
            ResearchUpdate(
                title="High Blood Cholesterol — Causes, Diagnosis & Management",
                source="NIH · NHLBI",
                published="Reference Resource",
                summary=(
                    "Comprehensive NHLBI guide covering LDL/HDL/triglyceride targets, heart-healthy lifestyle "
                    "strategies, and risk-factor assessment."
                ),
                url="https://www.nhlbi.nih.gov/health/blood-cholesterol",
            ),
            ResearchUpdate(
                title="2018 AHA/ACC Guideline on the Management of Blood Cholesterol",
                source="PubMed · Circulation (AHA/ACC)",
                published="2019 (PMID: 30586774)",
                summary=(
                    "Landmark cardiovascular guideline introducing personalized risk-enhancing factors "
                    "(including premature menopause and metabolic conditions) to guide prevention."
                ),
                url="https://pubmed.ncbi.nlm.nih.gov/30586774/",
            ),
            ResearchUpdate(
                title="Cholesterol — High Blood Cholesterol Information",
                source="Centers for Disease Control and Prevention (CDC)",
                published="Reference Resource",
                summary=(
                    "Emphasizes routine lipid-panel screening because dyslipidemia is typically symptomless, "
                    "plus practical prevention guidance."
                ),
                url="https://www.cdc.gov/cholesterol/",
            ),
        ],
        icon_svg=_ICONS["cholesterol"],
    ),
}


def get_condition(key: str) -> ConditionInfo | None:
    """Return a ConditionInfo entry by slug key (case-insensitive) or backend name."""
    norm = str(key or "").strip().lower()
    if norm in CONDITIONS_CATALOG:
        return CONDITIONS_CATALOG[norm]
    for item in CONDITIONS_CATALOG.values():
        if item.backend_key.lower() == norm or item.card_title.lower() == norm:
            return item
    return None


def get_condition_research_updates(condition_key: str) -> List[ResearchUpdate]:
    """Return curated credible research updates for a condition.

    Designed as a clean provider boundary so a verified live API (e.g., PubMed E-utilities)
    can be connected in the future without altering the UI layer.
    """
    info = get_condition(condition_key)
    return list(info.research_updates) if info is not None else []
