"use client";

import Link from "next/link";
import { useState } from "react";

const BLUE = "#00B5EF";

const CATEGORY_GROUPS = [
  { label: "뷰티", categories: ["뷰티-앱솔루트", "뷰티-스탠다드", "뷰티-색조"] },
  { label: "헤어&바디", categories: ["헤어바디-앱솔루트", "헤어바디-스탠다드", "헤어에센스", "옴므"] },
  { label: "기타", categories: ["건강기능식품", "식품", "리빙"] },
] as const;

type Category = "뷰티-앱솔루트"|"뷰티-스탠다드"|"뷰티-색조"|"헤어바디-앱솔루트"|"헤어바디-스탠다드"|"헤어에센스"|"옴므"|"건강기능식품"|"식품"|"리빙";
type PackagingType = "단상자" | "용기" | "파우치";

interface ScoreItem {
  id: string; name_ko: string; name_en: string;
  score: number; max_score: number;
  feedback_ko: string; feedback_en: string;
  item_pass: boolean;
}
interface ScoreResult {
  total_score: number; tier: "pass"|"review"|"fail";
  items: ScoreItem[]; summary_ko: string; category: string;
}

const PACKAGING: { value: PackagingType; label: string; desc: string }[] = [
  { value: "단상자", label: "단상자", desc: "종이 박스" },
  { value: "용기",   label: "용기",   desc: "병·튜브·펌프·자(Jar)" },
  { value: "파우치", label: "파우치", desc: "파우치 포장" },
];

const LABEL: React.CSSProperties = { fontWeight: 600, fontSize: "0.85rem", color: "#374151", display: "block", marginBottom: 4 };
const INPUT: React.CSSProperties = {
  width: "100%", padding: "0.6rem 0.75rem", border: "1.5px solid #e5e7eb",
  borderRadius: 8, fontSize: "0.9rem", outline: "none", boxSizing: "border-box",
};

export default function CreatePage() {
  const [category, setCategory] = useState<Category | "">("");
  const [packagingType, setPackagingType] = useState<PackagingType>("단상자");
  const [widthMm, setWidthMm] = useState("100");
  const [heightMm, setHeightMm] = useState("150");
  const [nameKo, setNameKo] = useState("");
  const [nameEn, setNameEn] = useState("");
  const [copy, setCopy] = useState("");
  const [funcDesc, setFuncDesc] = useState("");
  const [amount, setAmount] = useState("");
  const [color, setColor] = useState("#E8A598");
  const [productImage, setProductImage] = useState<File | null>(null);
  const [productPreview, setProductPreview] = useState("");
  const [loading, setLoading] = useState(false);
  const [resultUrl, setResultUrl] = useState("");
  const [error, setError] = useState("");
  const [scoreLoading, setScoreLoading] = useState(false);
  const [scoreResult, setScoreResult] = useState<ScoreResult | null>(null);
  const [scoreError, setScoreError] = useState("");

  const handleScore = async () => {
    if (!resultUrl || !category) return;
    setScoreLoading(true); setScoreError(""); setScoreResult(null);
    try {
      const blob = await (await fetch(resultUrl)).blob();
      const fd = new FormData();
      fd.append("image", new File([blob], "design.png", { type: "image/png" }));
      fd.append("category", category);
      fd.append("packaging_type", packagingType);
      fd.append("is_export", "false");
      fd.append("language", "ko");
      const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${api}/api/score`, { method: "POST", body: fd });
      if (!res.ok) throw new Error("채점 요청 실패");
      setScoreResult(await res.json());
    } catch (err) {
      setScoreError(err instanceof Error ? err.message : "채점 오류");
    } finally {
      setScoreLoading(false);
    }
  };

  const handleProductImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setProductImage(f);
    if (productPreview) URL.revokeObjectURL(productPreview);
    setProductPreview(URL.createObjectURL(f));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!category || !nameKo || !nameEn) return;
    setLoading(true); setError(""); setResultUrl("");
    try {
      const fd = new FormData();
      fd.append("category", category);
      fd.append("packaging_type", packagingType);
      fd.append("product_name_ko", nameKo);
      fd.append("product_name_en", nameEn);
      fd.append("copy_text", copy);
      fd.append("functional_desc", funcDesc);
      fd.append("content_amount", amount);
      fd.append("concept_color", color);
      fd.append("width_mm", widthMm);
      fd.append("height_mm", heightMm);
      if (productImage) fd.append("product_image", productImage);

      const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${api}/api/generate`, { method: "POST", body: fd });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "생성 오류");
      }
      const blob = await res.blob();
      if (resultUrl) URL.revokeObjectURL(resultUrl);
      setResultUrl(URL.createObjectURL(blob));
    } catch (err) {
      setError(err instanceof Error ? err.message : "오류가 발생했습니다.");
    } finally {
      setLoading(false);
    }
  };

  const canGenerate = !!category && !!nameKo && !!nameEn && !loading;
  const aspectNote = widthMm && heightMm
    ? Number(widthMm) > Number(heightMm) ? "가로형" : Number(heightMm) > Number(widthMm) ? "세로형" : "정방형"
    : "";

  return (
    <main style={{ maxWidth: 920, margin: "0 auto", padding: "2rem", fontFamily: "sans-serif", color: "#1a1a1a" }}>

      {/* 헤더 */}
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", borderBottom: `3px solid ${BLUE}`, paddingBottom: "1rem", marginBottom: "2rem" }}>
        <Link href="/" style={{ color: BLUE, textDecoration: "none", fontSize: "1.25rem" }}>←</Link>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.5rem" }}>애터미 디자인 만들기</h1>
          <p style={{ margin: "0.25rem 0 0", color: "#6b7280", fontSize: "0.875rem" }}>
            제품 정보와 실제 패키지 치수를 입력하면 가이드에 맞는 디자인 이미지를 자동 생성합니다
          </p>
        </div>
      </div>

      <div style={{ display: "flex", gap: "2rem", flexWrap: "wrap" }}>
        <form onSubmit={handleGenerate} style={{ flex: "1 1 380px", display: "flex", flexDirection: "column", gap: "1.25rem" }}>

          {/* 카테고리 */}
          <div>
            <label style={LABEL}>제품 카테고리 <span style={{ color: "#dc2626" }}>*</span></label>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              {CATEGORY_GROUPS.map(g => (
                <div key={g.label}>
                  <p style={{ margin: "0 0 0.3rem", fontSize: "0.72rem", fontWeight: 600, color: "#9ca3af", textTransform: "uppercase", letterSpacing: "0.05em" }}>{g.label}</p>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                    {g.categories.map(cat => {
                      const sel = category === cat;
                      return (
                        <label key={cat} style={{ padding: "0.35rem 0.7rem", border: `2px solid ${sel ? BLUE : "#e5e7eb"}`, borderRadius: 7, background: sel ? "#e0f5fd" : "#fff", cursor: "pointer", fontSize: "0.8rem", fontWeight: sel ? 600 : 400, color: sel ? "#0077a8" : "#374151", userSelect: "none" }}>
                          <input type="radio" name="cat" value={cat} checked={sel} onChange={() => setCategory(cat as Category)} style={{ display: "none" }} />
                          {sel && "✓ "}{cat}
                        </label>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* 용기 종류 */}
          <div>
            <label style={LABEL}>용기 종류</label>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              {PACKAGING.map(pt => {
                const sel = packagingType === pt.value;
                return (
                  <label key={pt.value} style={{ display: "flex", flexDirection: "column", alignItems: "center", padding: "0.5rem 0.875rem", border: `2px solid ${sel ? BLUE : "#e5e7eb"}`, borderRadius: 8, background: sel ? "#e0f5fd" : "#fff", cursor: "pointer", userSelect: "none", minWidth: 80, textAlign: "center" }}>
                    <input type="radio" name="packaging" value={pt.value} checked={sel} onChange={() => setPackagingType(pt.value)} style={{ display: "none" }} />
                    <span style={{ fontWeight: sel ? 700 : 500, color: sel ? "#0077a8" : "#374151", fontSize: "0.875rem" }}>{sel && "✓ "}{pt.label}</span>
                    <span style={{ fontSize: "0.7rem", color: "#9ca3af", marginTop: 2 }}>{pt.desc}</span>
                  </label>
                );
              })}
            </div>
          </div>

          {/* 패키지 치수 */}
          <div>
            <label style={LABEL}>패키지 전면 치수 (mm) <span style={{ color: "#dc2626" }}>*</span></label>
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: "0.75rem", color: "#6b7280", marginBottom: 4 }}>가로 (W)</div>
                <input type="number" min="10" max="1000" step="0.1" style={INPUT} value={widthMm} onChange={e => setWidthMm(e.target.value)} placeholder="예: 97" />
              </div>
              <span style={{ fontSize: "1.2rem", color: "#9ca3af", marginTop: 20 }}>×</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: "0.75rem", color: "#6b7280", marginBottom: 4 }}>세로 (H)</div>
                <input type="number" min="10" max="1000" step="0.1" style={INPUT} value={heightMm} onChange={e => setHeightMm(e.target.value)} placeholder="예: 148" />
              </div>
              {aspectNote && (
                <div style={{ marginTop: 20, padding: "0.3rem 0.6rem", background: "#e0f5fd", borderRadius: 6, fontSize: "0.78rem", color: "#0077a8", fontWeight: 600, whiteSpace: "nowrap" }}>
                  {aspectNote}
                </div>
              )}
            </div>
            <p style={{ margin: "0.375rem 0 0", fontSize: "0.75rem", color: "#9ca3af" }}>전면 디자인 영역 기준 — 예: 97×148 (세로형), 180×180 (정방형)</p>
          </div>

          {/* 제품명 */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }}>
            <div>
              <label style={LABEL}>국문 제품명 <span style={{ color: "#dc2626" }}>*</span></label>
              <input style={INPUT} value={nameKo} onChange={e => setNameKo(e.target.value)} placeholder="예: 애터미 착한 건망고 100" />
            </div>
            <div>
              <label style={LABEL}>영문 제품명 <span style={{ color: "#dc2626" }}>*</span></label>
              <input style={INPUT} value={nameEn} onChange={e => setNameEn(e.target.value)} placeholder="예: Atomy 100% Pure Dried Mango" />
            </div>
          </div>

          {/* 카피 */}
          <div>
            <label style={LABEL}>카피 문구</label>
            <input style={INPUT} value={copy} onChange={e => setCopy(e.target.value)} placeholder="예: 자연이 빚어낸 단맛과 쫀득함을 그대로" />
          </div>

          {/* 기능성 */}
          <div>
            <label style={LABEL}>기능성 문구 <span style={{ color: "#9ca3af", fontSize: "0.78rem" }}>(선택)</span></label>
            <input style={INPUT} value={funcDesc} onChange={e => setFuncDesc(e.target.value)} placeholder="예: 피부 보습에 도움을 줄 수 있음" />
          </div>

          {/* 내용량 */}
          <div>
            <label style={LABEL}>내용량 / 함량</label>
            <textarea style={{ ...INPUT, height: 72, resize: "vertical" }} value={amount} onChange={e => setAmount(e.target.value)}
              placeholder={"예: 총 중량 75g (275 kcal)\n15g X 5 개입"} />
            <p style={{ margin: "0.25rem 0 0", fontSize: "0.75rem", color: "#9ca3af" }}>줄바꿈 입력 시 컬러박스 내 여러 줄로 표시됩니다</p>
          </div>

          {/* 컬러 */}
          <div>
            <label style={LABEL}>컨셉 컬러</label>
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
              <input type="color" value={color} onChange={e => setColor(e.target.value)}
                style={{ width: 48, height: 40, border: "1.5px solid #e5e7eb", borderRadius: 8, cursor: "pointer", padding: 2 }} />
              <span style={{ fontSize: "0.875rem", color: "#6b7280" }}>{color} — 제품명·컬러박스에 적용</span>
            </div>
          </div>

          {/* 이미지 */}
          <div>
            <label style={LABEL}>컨셉 이미지 <span style={{ color: "#9ca3af", fontSize: "0.78rem" }}>(선택)</span></label>
            <label style={{ display: "block", border: "2px dashed #d1d5db", borderRadius: 8, padding: "0.875rem", textAlign: "center", cursor: "pointer", background: "#f9fafb" }}>
              <input type="file" accept="image/*" onChange={handleProductImage} style={{ display: "none" }} />
              {productPreview
                /* eslint-disable-next-line @next/next/no-img-element */
                ? <img src={productPreview} alt="preview" style={{ maxHeight: 100, objectFit: "contain" }} />
                : <span style={{ color: "#9ca3af", fontSize: "0.875rem" }}>이미지 클릭 또는 드래그</span>}
            </label>
          </div>

          {/* 생성 버튼 */}
          <button type="submit" disabled={!canGenerate}
            style={{ padding: "0.9rem", background: canGenerate ? BLUE : "#9ca3af", color: "#fff", border: "none", borderRadius: 10, fontSize: "1rem", fontWeight: 700, cursor: canGenerate ? "pointer" : "not-allowed" }}>
            {loading ? "디자인 생성 중…" : "✨ 디자인 생성"}
          </button>

          {error && <p style={{ color: "#dc2626", fontSize: "0.875rem" }}>오류: {error}</p>}
        </form>

        {/* 결과 */}
        <div style={{ flex: "1 1 340px", display: "flex", flexDirection: "column", gap: "1rem" }}>
          <h3 style={{ margin: 0, fontSize: "0.95rem", fontWeight: 700, color: "#374151" }}>생성된 디자인</h3>
          {resultUrl ? (
            <div style={{ border: "1.5px solid #e5e7eb", borderRadius: 12, overflow: "hidden", background: "#f9fafb" }}>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={resultUrl} alt="generated design" style={{ width: "100%", display: "block" }} />
            </div>
          ) : (
            <div style={{ border: "2px dashed #e5e7eb", borderRadius: 12, height: 400, display: "flex", alignItems: "center", justifyContent: "center", background: "#f9fafb" }}>
              <p style={{ color: "#9ca3af", fontSize: "0.875rem", textAlign: "center" }}>왼쪽에서 정보를 입력하고<br />디자인 생성 버튼을 눌러주세요</p>
            </div>
          )}
          {resultUrl && (
            <>
              <a href={resultUrl} download="atomy_design.png"
                style={{ display: "block", padding: "0.75rem", background: "#f0fdf4", border: "1.5px solid #16a34a", borderRadius: 8, textAlign: "center", color: "#16a34a", fontWeight: 600, fontSize: "0.9rem", textDecoration: "none" }}>
                ⬇ PNG 다운로드
              </a>

              {/* 더블체크 채점 버튼 */}
              <button onClick={handleScore} disabled={scoreLoading || !category}
                style={{ width: "100%", padding: "0.75rem", background: scoreLoading ? "#9ca3af" : "#0050a0", color: "#fff", border: "none", borderRadius: 8, fontSize: "0.9rem", fontWeight: 600, cursor: scoreLoading ? "not-allowed" : "pointer" }}>
                {scoreLoading ? "판독기 채점 중…" : "🔍 판독기로 더블체크"}
              </button>

              {/* 채점 결과 */}
              {scoreError && <p style={{ color: "#dc2626", fontSize: "0.8rem" }}>오류: {scoreError}</p>}
              {scoreResult && (() => {
                const TIER_COLOR = { pass: "#16a34a", review: "#b45309", fail: "#dc2626" };
                const TIER_BG   = { pass: "#f0fdf4", review: "#fffbeb", fail: "#fef2f2" };
                const TIER_LABEL = { pass: "✅ 합격", review: "🟡 조정/협의 필요", fail: "❌ 불합격" };
                const tc = TIER_COLOR[scoreResult.tier];
                const bg = TIER_BG[scoreResult.tier];
                return (
                  <div style={{ borderRadius: 10, overflow: "hidden", border: `1.5px solid ${tc}` }}>
                    <div style={{ background: bg, padding: "0.875rem 1rem", textAlign: "center" }}>
                      <div style={{ fontSize: "1.75rem", fontWeight: 800, color: tc }}>{scoreResult.total_score}점</div>
                      <div style={{ fontWeight: 700, color: tc, fontSize: "0.9rem" }}>{TIER_LABEL[scoreResult.tier]}</div>
                      <p style={{ margin: "0.5rem 0 0", fontSize: "0.78rem", color: "#374151" }}>{scoreResult.summary_ko}</p>
                    </div>
                    <div style={{ padding: "0.75rem 1rem", display: "flex", flexDirection: "column", gap: "0.5rem", background: "#fff" }}>
                      {scoreResult.items.map(item => {
                        const pct = item.score / item.max_score;
                        const c = pct >= 0.9 ? "#16a34a" : pct >= 0.6 ? "#d97706" : "#dc2626";
                        return (
                          <div key={item.id}>
                            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", marginBottom: 2 }}>
                              <div style={{ display: "flex", alignItems: "center", gap: "0.375rem" }}>
                                <span style={{ fontWeight: 600 }}>{item.name_ko}</span>
                                <span style={{ padding: "1px 6px", borderRadius: 3, fontSize: "0.68rem", fontWeight: 700, background: item.item_pass ? "#dcfce7" : "#fef2f2", color: item.item_pass ? "#16a34a" : "#dc2626" }}>
                                  {item.item_pass ? "합격" : "불합격"}
                                </span>
                              </div>
                              <span style={{ color: c, fontWeight: 700 }}>{item.score}/{item.max_score}</span>
                            </div>
                            <div style={{ height: 4, background: "#f3f4f6", borderRadius: 2 }}>
                              <div style={{ height: "100%", width: `${pct * 100}%`, background: c, borderRadius: 2 }} />
                            </div>
                            <p style={{ margin: "2px 0 0", fontSize: "0.72rem", color: "#6b7280" }}>{item.feedback_ko}</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })()}

              <div style={{ background: "#fffbeb", border: "1px solid #d97706", borderRadius: 8, padding: "0.75rem", fontSize: "0.78rem", color: "#92400e", lineHeight: 1.65 }}>
                ⚠️ 이 디자인은 애터미 가이드 기반 자동 생성 <strong>초안</strong>입니다.
                최종 디자인 컨펌은 반드시 본사 디자인 팀의 확인을 받으시기 바랍니다.
              </div>
            </>
          )}
        </div>
      </div>
    </main>
  );
}
