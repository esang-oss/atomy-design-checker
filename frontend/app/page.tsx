import Image from "next/image";
import Link from "next/link";

export default function Home() {
  return (
    <main
      className="wave-bg"
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: "sans-serif",
        padding: "2rem",
      }}
    >
      {/* 로고 영역 */}
      <div style={{ textAlign: "center", marginBottom: "3rem" }}>
        <Image
          src="/atomy-logo.png"
          alt="atomy美"
          width={90}
          height={90}
          style={{ objectFit: "contain", filter: "brightness(0) invert(1)", marginBottom: "1.25rem", opacity: 0.92 }}
        />

        <h1
          style={{
            margin: 0,
            fontSize: "clamp(2rem, 6vw, 3.25rem)",
            fontWeight: 800,
            color: "#fff",
            textShadow: "0 2px 16px rgba(0,100,160,0.25)",
            letterSpacing: "-0.01em",
            lineHeight: 1.2,
          }}
        >
          애터미 디자인 AI가이드
        </h1>
        <p
          style={{
            marginTop: "0.75rem",
            color: "rgba(255,255,255,0.85)",
            fontSize: "1rem",
            fontWeight: 400,
          }}
        >
          패키지 디자인 판독 · 가이드 기반 자동 생성
        </p>
      </div>

      {/* 버튼 */}
      <div
        style={{
          display: "flex",
          flexDirection: "row",
          gap: "1rem",
          width: "100%",
          maxWidth: 680,
          flexWrap: "wrap",
          justifyContent: "center",
        }}
      >
        <Link href="/check" style={{ textDecoration: "none", flex: "1 1 280px" }}>
          <button
            style={{
              width: "100%",
              padding: "1.5rem 1.5rem",
              background: "rgba(255,255,255,0.6)",
              border: "2px solid rgba(255,255,255,0.5)",
              borderRadius: 16,
              cursor: "pointer",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: "0.625rem",
              textAlign: "center",
              backdropFilter: "blur(8px)",
            }}
          >
            <span style={{ fontSize: "2.25rem" }}>🔍</span>
            <div style={{ fontWeight: 700, fontSize: "1.05rem", color: "#1a1a1a" }}>
              애터미 디자인 판독기
            </div>
            <div style={{ fontSize: "0.8rem", color: "#6b7280", lineHeight: 1.5 }}>
              이미지 업로드 → AI 채점<br />항목별 피드백 제공
            </div>
          </button>
        </Link>

        <Link href="/create" style={{ textDecoration: "none", flex: "1 1 280px" }}>
          <button
            style={{
              width: "100%",
              padding: "1.5rem 1.5rem",
              background: "rgba(0,100,200,0.55)",
              border: "2px solid rgba(255,255,255,0.4)",
              borderRadius: 16,
              cursor: "pointer",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: "0.625rem",
              textAlign: "center",
              backdropFilter: "blur(8px)",
            }}
          >
            <span style={{ fontSize: "2.25rem" }}>✨</span>
            <div style={{ fontWeight: 700, fontSize: "1.05rem", color: "#fff" }}>
              애터미 디자인 만들기
            </div>
            <div style={{ fontSize: "0.8rem", color: "rgba(255,255,255,0.8)", lineHeight: 1.5 }}>
              제품 정보 입력 → 자동 생성<br />가이드 기반 디자인 초안
            </div>
          </button>
        </Link>
      </div>

      <p style={{ marginTop: "2.5rem", fontSize: "0.75rem", color: "rgba(255,255,255,0.6)" }}>
        2021 Atomy Package Design Guide VER 3.0 기반
      </p>
    </main>
  );
}
