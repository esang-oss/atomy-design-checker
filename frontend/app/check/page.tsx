"use client";

import Link from "next/link";
import { useState } from "react";

/* ─── 언어 ─────────────────────────────────────────── */
type Lang = "ko" | "en";

const T = {
  ko: {
    title: "애터미 디자인 판독기",
    subtitle: "이 디자인, 정말 애터미스럽다고 확신하세요? 가이드는 한 번 보고 올리신 거죠?",
    passThreshold: "합격 기준: 90점 이상",
    step1: "STEP 1  제품 카테고리 선택",
    packagingLabel: "용기 종류",
    exportLabel: "해외 수출용 제품",
    exportNote: "(체크 시 수출국 현지 언어 > 영문 기준 적용)",
    step2: "STEP 2  디자인 이미지 업로드",
    imageGuideTitle: "📌 정확한 채점을 위한 이미지 가이드",
    imageGuide: ["최적: 디자인 시안(AI 파일)에서 캡처한 전면 평면 이미지", "가능: 실제 제품을 정면 직각으로 촬영한 사진", "비추천: 비스듬한 각도·원근감 있는 사진 (비율 왜곡으로 채점 정확도 저하)"],
    selectFile: "이미지 파일 선택",
    dragHint: " 또는 드래그 (JPG · PNG · WEBP · 최대 10MB)",
    noCategory: "⚠️ 카테고리를 먼저 선택해주세요.",
    submitBtn: "채점 시작",
    loadingBtn: "채점 중… (약 15~30초 소요)",
    resultTitle: "항목별 채점 결과",
    tierPass: "✅ 합격",
    tierReview: "🟡 조정 / 협의 필요",
    tierFail: "❌ 불합격",
    tierPassMsg: "애터미 패키지 디자인 가이드를 충분히 준수하고 있습니다. 최종 승인 전 반드시 본사 디자인 팀의 공식 확인을 받으시기 바랍니다.",
    tierReviewMsg: "가이드 미 적용 부분이 일부 있습니다. 본사 디자인팀에 필히 최종확인을 받아 진행 가능하며, 가이드 미 적용 부분에 대해서는 본사 디자인과 협의가 필요합니다.",
    tierFailMsg: "디자인 가이드와 상당한 차이가 있습니다. 채점 항목의 피드백을 확인하고 가이드에 맞게 수정 후 재제출해주세요.",
    disclaimer: "이 채점 결과는 애터미 패키지 디자인 가이드 준수 여부를 신속하게 사전 검토하기 위한 참고 자료입니다.\n본 점수는 공식 디자인 컨펌을 의미하지 않으며, 최종 디자인 컨펌은 반드시 본사 디자인 팀의 공식 확인을 통해 이루어져야 합니다.",
    score: "점",
    of: "/",
    exportTag: "✈️ 수출용",
    domesticTag: "🇰🇷 국내용",
  },
  en: {
    title: "Atomy Design Analyzer",
    subtitle: "Confident this looks like Atomy? Did you actually check the guide before uploading?",
    passThreshold: "Pass: 90 points or above",
    step1: "STEP 1  Product Category",
    packagingLabel: "Packaging Type",
    exportLabel: "Export Product",
    exportNote: "(When checked: local language > English rule applies)",
    step2: "STEP 2  Upload Design Image",
    imageGuideTitle: "📌 Image Guide for Accurate Scoring",
    imageGuide: ["Best: Flat front-face export from design file (AI/PSD)", "OK: Straight-on photo taken from directly in front", "Not recommended: Angled or perspective shots (distorts proportions)"],
    selectFile: "Select Image File",
    dragHint: " or drag & drop (JPG · PNG · WEBP · max 10MB)",
    noCategory: "⚠️ Please select a category first.",
    submitBtn: "Start Scoring",
    loadingBtn: "Scoring… (approx. 15–30 sec)",
    resultTitle: "Score by Category",
    tierPass: "✅ Pass",
    tierReview: "🟡 Needs Adjustment / Review",
    tierFail: "❌ Fail",
    tierPassMsg: "This design sufficiently complies with Atomy's package design guidelines. Final design confirmation must be obtained from the HQ Design Team before official approval.",
    tierReviewMsg: "Some areas do not fully comply with the guide. Proceed only after receiving final confirmation from the HQ Design Team. Areas not in compliance require consultation with the HQ Design Team.",
    tierFailMsg: "There are significant deviations from the design guide. Please review the item feedback, make necessary corrections, and resubmit.",
    disclaimer: "This scoring result is a preliminary reference tool for quickly reviewing compliance with Atomy's package design guidelines.\nThe score does not constitute official design approval. Final design confirmation must be obtained through the official review process with Atomy HQ Design Team.",
    score: " pts",
    of: "/",
    exportTag: "✈️ Export",
    domesticTag: "🇰🇷 Domestic",
  },
} as const;

const PACKAGING_TYPES_KO = ["단박스", "용기", "파우치"] as const;
const PACKAGING_TYPES_EN = ["Single Box", "Container", "Pouch"] as const;
type PackagingType = (typeof PACKAGING_TYPES_KO)[number];

const PKG_MAP: Record<PackagingType, { en: string; desc_ko: string; desc_en: string }> = {
  "단박스": { en: "단박스", desc_ko: "종이 박스 단상자", desc_en: "Cardboard box" },
  "용기":   { en: "용기",   desc_ko: "병·자·튜브·펌프 등", desc_en: "Bottle / Jar / Tube / Pump" },
  "파우치": { en: "파우치", desc_ko: "파우치 포장재", desc_en: "Pouch" },
};

const CATEGORY_GROUPS_KO = [
  { label: "뷰티 (Beauty)", label_en: "Beauty", categories: ["뷰티-앱솔루트", "뷰티-스탠다드", "뷰티-색조"] },
  { label: "헤어 & 바디 (Hair & Body)", label_en: "Hair & Body", categories: ["헤어바디-앱솔루트", "헤어바디-스탠다드", "헤어에센스", "옴므"] },
  { label: "기타", label_en: "Others", categories: ["건강기능식품", "식품", "리빙"] },
] as const;

const CAT_EN: Record<string, string> = {
  "뷰티-앱솔루트": "Beauty – Absolute", "뷰티-스탠다드": "Beauty – Standard", "뷰티-색조": "Beauty – Color",
  "헤어바디-앱솔루트": "Hair&Body – Absolute", "헤어바디-스탠다드": "Hair&Body – Standard",
  "헤어에센스": "Hair Essence", "옴므": "Homme",
  "건강기능식품": "Health Supplement", "식품": "Food", "리빙": "Living",
};

type Category = "뷰티-앱솔루트"|"뷰티-스탠다드"|"뷰티-색조"|"헤어바디-앱솔루트"|"헤어바디-스탠다드"|"헤어에센스"|"옴므"|"건강기능식품"|"식품"|"리빙";

interface ScoreItem {
  id: string;
  name_ko: string; name_en: string;
  score: number; max_score: number;
  feedback_ko: string; feedback_en: string;
  item_pass: boolean;
}
interface ScoreResult {
  total_score: number; tier: "pass"|"review"|"fail"; pass: boolean;
  items: ScoreItem[];
  summary_ko: string; summary_en: string;
  category: string; packaging_type: string; is_export: boolean;
}

const BLUE = "#00B5EF";
const TIER_COLOR = { pass: "#16a34a", review: "#b45309", fail: "#dc2626" };
const TIER_BG    = { pass: "#f0fdf4", review: "#fffbeb", fail: "#fef2f2" };
const TIER_BORDER= { pass: "#16a34a", review: "#d97706", fail: "#dc2626" };

export default function Home() {
  const [lang, setLang] = useState<Lang>("ko");
  const t = T[lang];

  const [category, setCategory] = useState<Category | "">("");
  const [packagingType, setPackagingType] = useState<PackagingType>("단박스");
  const [isExport, setIsExport] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ScoreResult | null>(null);
  const [error, setError] = useState("");

  const applyFile = (f: File) => {
    setFile(f);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(URL.createObjectURL(f));
    setResult(null); setError("");
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) applyFile(f);
  };

  const [isDragging, setIsDragging] = useState(false);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => setIsDragging(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const f = e.dataTransfer.files?.[0];
    if (f && ["image/jpeg", "image/png", "image/webp"].includes(f.type)) {
      applyFile(f);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !category) return;
    setLoading(true); setError("");
    try {
      const fd = new FormData();
      fd.append("image", file);
      fd.append("category", category);
      fd.append("packaging_type", packagingType);
      fd.append("is_export", String(isExport));
      fd.append("language", lang);
      const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${api}/api/score`, { method: "POST", body: fd });
      if (!res.ok) { const err = await res.json().catch(() => ({})); throw new Error(err.detail || "Error"); }
      setResult(await res.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
    } finally { setLoading(false); }
  };

  const barColor = (s: number, m: number) => { const p = s/m; return p>=0.9?"#16a34a":p>=0.6?"#d97706":"#dc2626"; };
  const canSubmit = !!file && !!category && !loading;
  const tierMeta = result ? {
    color: TIER_COLOR[result.tier], bg: TIER_BG[result.tier], border: TIER_BORDER[result.tier],
    label: t[`tier${result.tier.charAt(0).toUpperCase()+result.tier.slice(1)}` as keyof typeof t] as string,
    msg: t[`tier${result.tier.charAt(0).toUpperCase()+result.tier.slice(1)}Msg` as keyof typeof t] as string,
  } : null;

  return (
    <main style={{ maxWidth: 860, margin: "0 auto", padding: "2rem", fontFamily: "sans-serif", color: "#1a1a1a" }}>

      {/* 헤더 */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", borderBottom: `3px solid ${BLUE}`, paddingBottom: "1rem", marginBottom: "2rem" }}>
        <div style={{ display: "flex", alignItems: "flex-start", gap: "0.75rem" }}>
          <Link href="/" style={{ color: BLUE, textDecoration: "none", fontSize: "1.25rem", paddingTop: "0.15rem" }}>←</Link>
          <div>
            <h1 style={{ margin: 0, fontSize: "1.75rem" }}>{t.title}</h1>
            <p style={{ margin: "0.4rem 0 0", color: "#6b7280", fontSize: "0.9rem" }}>
              {t.subtitle} &nbsp;|&nbsp; <strong>{t.passThreshold}</strong>
            </p>
          </div>
        </div>
        {/* 언어 토글 */}
        <div style={{ display: "flex", gap: 4, background: "#f3f4f6", borderRadius: 8, padding: 3, flexShrink: 0 }}>
          {(["ko", "en"] as Lang[]).map((l) => (
            <button key={l} onClick={() => setLang(l)}
              style={{ padding: "0.3rem 0.75rem", borderRadius: 6, border: "none", cursor: "pointer", fontWeight: 600, fontSize: "0.85rem",
                background: lang === l ? "#fff" : "transparent",
                color: lang === l ? BLUE : "#9ca3af",
                boxShadow: lang === l ? "0 1px 3px rgba(0,0,0,0.12)" : "none",
              }}>
              {l === "ko" ? "한국어" : "English"}
            </button>
          ))}
        </div>
      </div>

      <form onSubmit={handleSubmit}>

        {/* STEP 1 */}
        <section style={{ marginBottom: "1.75rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 700, margin: "0 0 0.875rem", color: "#374151" }}>{t.step1}</h2>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.875rem" }}>
            {CATEGORY_GROUPS_KO.map((group) => (
              <div key={group.label}>
                <p style={{ margin: "0 0 0.375rem", fontSize: "0.75rem", fontWeight: 600, color: "#9ca3af", letterSpacing: "0.05em", textTransform: "uppercase" }}>
                  {lang === "ko" ? group.label : group.label_en}
                </p>
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
                  {group.categories.map((cat) => {
                    const sel = category === cat;
                    return (
                      <label key={cat} style={{ display: "flex", alignItems: "center", gap: "0.3rem", padding: "0.45rem 0.875rem",
                        border: `2px solid ${sel ? BLUE : "#e5e7eb"}`, borderRadius: 8,
                        background: sel ? "#e0f5fd" : "#fff", cursor: "pointer",
                        fontWeight: sel ? 600 : 400, color: sel ? "#0077a8" : "#374151",
                        fontSize: "0.875rem", userSelect: "none", transition: "all 0.12s" }}>
                        <input type="radio" name="category" value={cat} checked={sel}
                          onChange={() => { setCategory(cat as Category); setResult(null); setError(""); }}
                          style={{ display: "none" }} />
                        {sel && <span style={{ color: BLUE }}>✓</span>}
                        {lang === "ko" ? cat : CAT_EN[cat]}
                      </label>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          {/* 용기 종류 */}
          <div style={{ marginTop: "1.125rem" }}>
            <p style={{ margin: "0 0 0.375rem", fontSize: "0.75rem", fontWeight: 600, color: "#9ca3af", letterSpacing: "0.05em", textTransform: "uppercase" }}>
              {t.packagingLabel}
            </p>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              {PACKAGING_TYPES_KO.map((pkg, i) => {
                const sel = packagingType === pkg;
                return (
                  <label key={pkg} style={{ display: "flex", flexDirection: "column", alignItems: "center",
                    padding: "0.5rem 1rem", border: `2px solid ${sel ? BLUE : "#e5e7eb"}`, borderRadius: 8,
                    background: sel ? "#e0f5fd" : "#fff", cursor: "pointer", userSelect: "none",
                    transition: "all 0.12s", minWidth: 90 }}>
                    <input type="radio" name="packaging_type" value={pkg} checked={sel}
                      onChange={() => { setPackagingType(pkg); setResult(null); }} style={{ display: "none" }} />
                    <span style={{ fontWeight: sel ? 700 : 500, color: sel ? "#0077a8" : "#374151", fontSize: "0.875rem" }}>
                      {sel && "✓ "}{lang === "ko" ? pkg : PACKAGING_TYPES_EN[i]}
                    </span>
                    <span style={{ fontSize: "0.7rem", color: "#9ca3af", marginTop: 2 }}>
                      {lang === "ko" ? PKG_MAP[pkg].desc_ko : PKG_MAP[pkg].desc_en}
                    </span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 수출용 */}
          <label style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem", marginTop: "0.875rem", cursor: "pointer" }}>
            <input type="checkbox" checked={isExport} onChange={(e) => { setIsExport(e.target.checked); setResult(null); }} style={{ width: 16, height: 16 }} />
            <span style={{ fontSize: "0.875rem", color: "#374151" }}>
              {t.exportLabel}<span style={{ color: "#9ca3af", marginLeft: 4 }}>{t.exportNote}</span>
            </span>
          </label>
        </section>

        {/* STEP 2 */}
        <section style={{ marginBottom: "1.25rem" }}>
          <h2 style={{ fontSize: "1rem", fontWeight: 700, margin: "0 0 0.5rem", color: "#374151" }}>{t.step2}</h2>
          <div style={{ background: "#f0f9ff", border: "1px solid #bae6fd", borderRadius: 8, padding: "0.625rem 0.875rem", marginBottom: "0.75rem", fontSize: "0.8rem", color: "#0369a1" }}>
            <strong>{t.imageGuideTitle}</strong>
            <ul style={{ margin: "0.25rem 0 0", paddingLeft: "1.25rem", lineHeight: 1.7 }}>
              {t.imageGuide.map((g, i) => <li key={i}>{g}</li>)}
            </ul>
          </div>
          <label
            style={{ display: "block", border: `2px dashed ${isDragging ? BLUE : "#d1d5db"}`, borderRadius: 10, padding: "1.5rem", textAlign: "center", background: isDragging ? "#e0f5fd" : "#f9fafb", cursor: "pointer", transition: "all 0.15s" }}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={handleFileChange} style={{ display: "none" }} />
            <span style={{ color: BLUE, fontWeight: 600 }}>{t.selectFile}</span>
            <span style={{ color: "#6b7280" }}>{t.dragHint}</span>
            {file && <p style={{ margin: "0.5rem 0 0", fontSize: "0.875rem", color: "#374151" }}>{file.name} ({(file.size/1024/1024).toFixed(2)} MB)</p>}
          </label>
          {preview && (
            <div style={{ textAlign: "center", marginTop: "0.875rem" }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={preview} alt="preview" style={{ maxWidth: "100%", maxHeight: 280, objectFit: "contain", borderRadius: 8, border: "1px solid #e5e7eb" }} />
            </div>
          )}
        </section>

        {!category && file && <p style={{ color: "#d97706", fontSize: "0.875rem", marginBottom: "0.5rem" }}>{t.noCategory}</p>}

        <button type="submit" disabled={!canSubmit} style={{
          width: "100%", padding: "0.9rem", background: canSubmit ? BLUE : "#9ca3af",
          color: "#fff", border: "none", borderRadius: 10, fontSize: "1rem", fontWeight: 700,
          cursor: canSubmit ? "pointer" : "not-allowed", letterSpacing: "0.02em" }}>
          {loading ? t.loadingBtn : t.submitBtn}
        </button>
      </form>

      {error && <div style={{ marginTop: "1rem", padding: "1rem", background: "#fef2f2", border: "1px solid #fca5a5", borderRadius: 8, color: "#dc2626" }}>{error}</div>}

      {result && tierMeta && (
        <div style={{ marginTop: "2.25rem" }}>

          {/* 총점 카드 */}
          <div style={{ padding: "1.75rem", textAlign: "center", background: tierMeta.bg, border: `2px solid ${tierMeta.border}`, borderRadius: 12, marginBottom: "1.5rem" }}>
            <div style={{ fontSize: "0.82rem", color: "#6b7280", marginBottom: 6 }}>
              [{lang === "ko" ? result.category : CAT_EN[result.category]}]
              {result.packaging_type ? ` · ${result.packaging_type}` : ""}
              {" · "}{result.is_export ? t.exportTag : t.domesticTag}
            </div>
            <div style={{ fontSize: "3.75rem", fontWeight: 900, lineHeight: 1, color: tierMeta.color }}>
              {result.total_score}<span style={{ fontSize: "1.5rem", fontWeight: 600 }}>{t.score}</span>
            </div>
            <div style={{ fontSize: "1.15rem", fontWeight: 700, marginTop: 8, color: tierMeta.color }}>
              {tierMeta.label}
            </div>
            <p style={{ margin: "0.75rem auto 0", maxWidth: 540, color: "#374151", fontSize: "0.9rem", lineHeight: 1.65 }}>
              {tierMeta.msg}
            </p>
            {(result.summary_ko || result.summary_en) && (
              <p style={{ margin: "0.75rem auto 0", maxWidth: 600, color: "#6b7280", fontSize: "0.875rem", lineHeight: 1.6, fontStyle: "italic" }}>
                {lang === "en" ? result.summary_en : result.summary_ko}
              </p>
            )}
          </div>

          {/* 항목별 */}
          <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.875rem" }}>{t.resultTitle}</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", marginBottom: "2rem" }}>
            {result.items.map((item) => (
              <div key={item.id} style={{ padding: "1rem 1.125rem", background: "#fff", border: "1px solid #e5e7eb", borderLeft: `5px solid ${barColor(item.score, item.max_score)}`, borderRadius: 10 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <span style={{ fontWeight: 600 }}>{lang === "en" ? (item.name_en || item.name_ko) : (item.name_ko || item.name_en)}</span>
                    <span style={{
                      padding: "2px 8px", borderRadius: 4, fontSize: "0.72rem", fontWeight: 700,
                      background: item.item_pass ? "#dcfce7" : "#fef2f2",
                      color: item.item_pass ? "#16a34a" : "#dc2626",
                      border: `1px solid ${item.item_pass ? "#16a34a" : "#dc2626"}`,
                    }}>
                      {lang === "en" ? (item.item_pass ? "Pass" : "Fail") : (item.item_pass ? "합격" : "불합격")}
                    </span>
                  </div>
                  <span style={{ fontWeight: 700, color: barColor(item.score, item.max_score) }}>{item.score} {t.of} {item.max_score}{t.score}</span>
                </div>
                <div style={{ height: 5, background: "#f3f4f6", borderRadius: 3, marginBottom: 8 }}>
                  <div style={{ height: "100%", width: `${(item.score/item.max_score)*100}%`, background: barColor(item.score, item.max_score), borderRadius: 3, transition: "width 0.4s" }} />
                </div>
                <p style={{ margin: 0, color: "#4b5563", fontSize: "0.875rem", lineHeight: 1.55 }}>{lang === "en" ? (item.feedback_en || item.feedback_ko) : (item.feedback_ko || item.feedback_en)}</p>
              </div>
            ))}
          </div>

          {/* 면책 고지 */}
          <div style={{ borderTop: "1px solid #e5e7eb", paddingTop: "1.25rem", textAlign: "center" }}>
            <p style={{ margin: 0, fontSize: "0.78rem", color: "#9ca3af", lineHeight: 1.75, fontStyle: "italic", whiteSpace: "pre-line" }}>
              {t.disclaimer}
            </p>
            <p style={{ margin: "0.5rem 0 0", fontSize: "0.72rem", color: "#c4c9d4", letterSpacing: "0.04em" }}>
              ATOMY DESIGN CHECKER · Powered by Gemini Vision AI
            </p>
          </div>

        </div>
      )}
    </main>
  );
}
