import csv
import sys
import json
import re
from pathlib import Path

# --- Signaux forts : gagnent toujours, même face à un EXCLUDE ---
STRONG_KEEP_PATTERNS = [
    # Graphic design — toujours pertinent, même avec catégorie produit
    r"graphic design",
    r"\bgraphiste\b",
    r"\binfographiste\b",
    # eCommerce — toujours pertinent
    r"ecommerce|e-commerce|e commerce",
    r"\becom\b",
    # Creative/content/brand/digital/studio operations — override "operations" exclude
    r"(creative|content|brand|digital|studio).*operation",
    r"operation.*(creative|content|brand|digital|studio)",
    # Product content/photography/visual — override "product" exclude
    r"product.*(photo|image|visual|content|video|catalog)",
    r"(photo|image|visual|content|video|catalog).*product",
    # Catalog — toujours pertinent
    r"catalog|catalogue",
]

EXCLUDE_PATTERNS = [
    # Titres explicitement hors scope
    r"product designer",
    r"product development",
    r"trade marketing",
    r"visual merchandis",       # visual merchandiser/merchandising (in-store)
    r"\bdeveloper\b",
    r"\bengineer\b",
    r"\b(it)\b",
    r"\bfinance\b",
    r"\bfinancial\b",
    r"\b(hr)\b",
    r"human resources",
    r"\blegal\b",
    r"\bcounsel\b",
    r"\boperations\b",
    r"supply chain",
    r"\blogistic",
    r"\baccounting\b",
    r"\brecruit",
    r"\bsecurity\b",
    r"\bdata engineer",
    r"\bdevops\b",
    r"\bprocurement\b",
    r"\bstore manager\b",
    r"\bretail manager\b",
    # Sales
    r"\bsales\b",
    r"account executive",
    r"account manager",
    r"business development",
    r"\b(sdr|bdr|ae)\b",
    r"inside sales",
    r"field sales",
    r"revenue manager",
    r"revenue director",
    # Marketing performance/acquisition (pas le bon persona)
    r"product marketing",
    r"\bacquisition\b",
    r"performance marketing",
    r"paid media",
    r"paid search",
    r"paid social",
    r"ppc manager",
    r"sem manager",
    r"seo manager",
    r"\bseo\b",
    r"\bsem\b",
    # UX/UI roles (hors scope)
    r"\bux\b",
    r"\bui\b",
    r"user experience",
    r"experience design",
    r"interaction design",
    # Rôles génériques/ambigus
    r"\bceo\b",
    r"chief executive",
    r"chief commercial",
    r"\bgeneral manager\b",
    r"\bproduct manager\b",
    r"design system",
    r"product design",
    r"product management",
    r"industrial design",
    r"\bhead of product\b",
    r"\bmarketing specialist\b",
    r"\bchannel marketing\b",
    r"responsable de p[oô]le",
    r"account management",
    # Design physique / produit / R&D
    r"design.*model",
    r"design and development",
    r"advanced design",
    r"industrial design",
    r"\byarn\b",
    # In-store / fixtures / environnement
    r"\bfixture\b",
    r"environ.*design",
    r"merchandising visuel",
    # Texte / non-visuel
    r"\bcopywriter\b",
    r"\bloyalty\b",
    # Web dev / full-stack (UX)
    r"\bweb design\b",
    r"full stack designer",
    # Merchandising C-level générique
    r"chief merchandis",
    # Retail marketing (in-store, pas digital)
    r"retail marketing",
    # Designer + catégorie produit = designer produit (pas contenu visuel)
    r"designer.*(footwear|sportstyle|apparel|furniture|hardwar)",
    # Creative/design director/manager qualifié "product" = design produit
    r"(creative|design)\s*(director|manager|lead).*\bproduct\b",
]

KEEP_PATTERNS = [
    # eCommerce — toutes variantes
    r"ecommerce",
    r"e-commerce",
    r"e commerce",
    r"\becom\b",
    r"\be-com\b",
    r"vp.*ecom",
    r"vp.*digital",
    r"vp.*content",
    r"vp.*creative",
    r"vp.*design",
    r"vp.*brand",
    r"vp.*market",
    r"vp of ecom",
    r"vp of digital",
    r"vp of content",
    r"vp of creative",
    r"vp of design",
    r"vp of brand",
    r"vp of market",
    # Director level
    r"director.*ecom",
    r"director.*digital",
    r"director.*content",
    r"director.*creative",
    r"director.*design",
    r"director.*brand",
    r"director.*market",
    r"director.*catalog",
    r"director.*visual",
    r"director of brand",
    r"director of design",
    # Head of
    r"head of.*ecom",
    r"head of.*digital",
    r"head of.*content",
    r"head of.*creative",
    r"head of.*design",
    r"head of.*brand",
    r"head of.*market",
    r"head of.*catalog",
    r"head of.*visual",
    # C-level
    r"chief marketing",
    r"chief digital",
    r"chief creative",
    r"chief content",
    r"\bcmo\b",
    r"\bcco\b",
    r"\bcdmo\b",
    # Creative & design
    r"creative director",
    r"creative lead",
    r"creative manager",
    r"studio director",
    r"studio manager",
    r"visual manager",
    r"visual director",
    r"visual lead",
    r"art director",
    r"design director",
    r"design manager",
    # Content
    r"\bcontent director\b",
    r"\bcontent manager\b",
    r"\bcontent lead\b",
    r"\bcontent strategist\b",
    # Digital
    r"\bdigital director\b",
    r"\bdigital manager\b",
    r"\bdigital lead\b",
    # Catalog
    r"catalog",
    r"catalogue",
    # Brand
    r"\bbrand director\b",
    r"\bbrand manager\b",
    r"\bbrand lead\b",
    # Marketing (senior uniquement)
    r"marketing director",
    r"marketing manager",
    r"\bcmo\b",
    r"chief marketing",
    # Digital merchandising uniquement
    r"digital.*merchandis",
    # Graphic designers / 3D artists
    r"graphic design",
    r"\bgraphiste\b",
    r"\binfographiste\b",
    r"3d\s*(artist|designer|motion|mold)",
    r"packaging design",
    r"design.*packaging",
    r"\bdigital designer\b",
    r"\bbrand designer\b",
    r"\bcreative designer\b",
    r"\bconcept designer\b",
    r"\bvisual designer\b",
    r"\bdigital imaging\b",
    r"\bproduction designer\b",
    r"motion graphic",
    # French roles — marketing, communication, création
    r"responsable.*marketing",
    r"responsable.*communication",
    r"responsable.*marque",
    r"responsable.*cr[ée]ation",
    r"responsable.*studio",
    r"directeur.*marketing",
    r"directeur.*communication",
    r"directeur.*marque",
    r"directeur.*artistique",
    r"charg[ée].*marketing",
    r"charg[ée].*communication",
    # Creative production / project managers
    r"creative.*production",
    r"creative.*project",
    r"content.*production",
    # Brand marketing / communication
    r"brand.*marketing",
    r"brand.*communicat",
    # CDO (Chief Digital/Design Officer)
    r"\bcdo\b",
    # Vice President (spelled out) — forward + reverse order
    r"vice president.*(digital|content|creative|design|brand|market|ecom)",
    r"(digital|content|creative|design|brand|market).*vice president",
    # Director — reverse order (keyword before "director")
    r"(digital|content|creative|design|brand|market).*\bdirector\b",
    # Chief Design
    r"chief.*design",
    # Designers génériques (senior/lead, variations)
    r"\bsenior designer\b",
    r"\bdesigner graphique\b",
    r"\bgraphic artist\b",
    # Creative roles (broader)
    r"creative.*(strateg|develop|servic|content)",
    # Content creation / strategy
    r"\bcontent creat",
    r"digital content",
    r"content.*strateg",
    r"content.*project",
    r"product content",
    r"cr[ée]ateur.*contenu",
    # Photography / retouching (production visuelle)
    r"\bphotograph",
    r"\bretouche",
    # Digital production
    r"digital production",
    # Visual design (plus large que visual designer)
    r"visual design",
    # Art direction (couvre "art director" + "art direction")
    r"art direction",
    # Communications manager/director (EN)
    r"communicat.*(manager|director)",
    # Brand creative / design
    r"brand.*(creative|design)",
    # Brand roles (strategy, development, management — broader)
    r"\bbrand\b.*\bmanager\b",
    r"\bmanager\b.*\bbrand\b",
    r"brand.*(strateg|develop|activat|experience|growth)",
    # Design AI, Digital Artist
    r"design ai",
    r"\bdigital artist\b",
    # Digital commerce / DTC
    r"digital commerce",
    r"\bdtc\b",
    r"direct to consumer",
    # Creative studio, creative ops, digital creative
    r"creative studio",
    r"creative.*ops",
    r"digital creative",
    # 3D (broader)
    r"3d.*artist",
    r"3d solution",
    # Digital assets / video production
    r"digital asset",
    r"video production",
    # Typo-tolerant: "design dir(ector/ctor)"
    r"design\sdir",
    # Typo-tolerant: "digit(i)al content"
    r"digit.*content",
    # Chief + marketing (broader, couvre "Chief Product & Marketing Officer")
    r"chief.*marketing",
]

def detect_title_column(fieldnames):
    candidates = ["job title", "title", "jobtitle", "position", "fonction", "poste"]
    for f in fieldnames:
        if f.lower().strip() in candidates:
            return f
    return None

def classify(title):
    t = title.lower().strip()
    # 1. Signaux forts — toujours garder, même si un EXCLUDE matche aussi
    for p in STRONG_KEEP_PATTERNS:
        if re.search(p, t, re.IGNORECASE):
            return "keep"
    # 2. Exclude
    for p in EXCLUDE_PATTERNS:
        if re.search(p, t, re.IGNORECASE):
            return "exclude"
    # 3. Keep régulier
    for p in KEEP_PATTERNS:
        if re.search(p, t, re.IGNORECASE):
            return "keep"
    return "review"

def process(input_path, output_dir="."):
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)

    kept, excluded, to_review = [], [], []

    with open(input_path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        title_col = detect_title_column(fieldnames)

        if not title_col:
            print(json.dumps({"error": f"No title column found. Columns detected: {fieldnames}"}))
            sys.exit(1)

        for row in reader:
            title = row.get(title_col, "")
            status = classify(title)
            row["_status"] = status
            if status == "keep":
                kept.append(row)
            elif status == "exclude":
                excluded.append(row)
            else:
                to_review.append(row)

    out_fields = list(fieldnames) + ["_status"]

    def write(rows, name):
        if not rows:
            return
        with open(output_dir / name, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=out_fields)
            w.writeheader()
            w.writerows(rows)

    write(kept, "contacts_keep.csv")
    write(excluded, "contacts_excluded.csv")
    write(to_review, "contacts_review.csv")

    review_list = []
    for r in to_review:
        review_list.append({
            "first_name": r.get("first name") or r.get("First Name") or r.get("firstname") or "",
            "last_name": r.get("last name") or r.get("Last Name") or r.get("lastname") or "",
            "company": r.get("company") or r.get("Company") or r.get("organization") or "",
            "title": r.get(title_col, ""),
        })

    summary = {
        "title_column_detected": title_col,
        "total": len(kept) + len(excluded) + len(to_review),
        "auto_kept": len(kept),
        "auto_excluded": len(excluded),
        "to_review": len(to_review),
        "review_contacts": review_list
    }

    with open(output_dir / "review_summary.json", 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: python filter_contacts.py <input.csv> [output_dir]"}))
        sys.exit(1)
    process(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "output")
