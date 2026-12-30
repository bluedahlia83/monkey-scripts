// ==UserScript==
// @name         Selective Font Replacer
// @namespace    local
// @version      2.0.2
// @description  대상 폰트를 로컬 폰트로 교체 및 웹폰트 차단
// @author       bluedahlia83
// @match        *://*/*
// @run-at       document-start
// @grant        none
// ==/UserScript==

"use strict";

const CONFIG = {
  fallbackFamily: "MixedCJK",
  // 교체 및 웹폰트 차단 대상 목록
  targetFonts: [
    "Yu Gothic",
    "Yu Gothic Medium",
    "游ゴシック",
    "游ゴシック Medium",
    "Segoe UI",
    "Roboto",
    "Arial",
    "Helvetica",
    "Tahoma",
    "Verdana",
    "Apple SD Gothic Neo",
    "Meiryo",
    "メイリオ",
    "새굴림",
    "돋움",
    "돋움체",
    "Dotum",
    "DotumChe",
    "굴림",
    "굴림체",
    "Gulim",
    "GulimChe",
    "바탕",
    "바탕체",
    "Batang",
    "BatangChe",
    "맑은 고딕",
    "malgun",
    "Malgun Gothic",
    "SpotifyMixUI",
    "Motiva Sans",
    "Toss Product Sans",
    "Noto Sans KR",
    "Noto Sans JP",
  ],
  // 우선순위 위 -> 아래 (최상단이 가장 먼저 적용)
  localFontGroups: [
    // CJK 통합 폰트
    {
      "100": "!UCPN_CJK-Regular",
      "200": "!UCPN_CJK-Regular",
      "300": "!UCPN_CJK-Regular",
      "400": "!UCPN_CJK-Medium",
      "500": "!UCPN_CJK-Medium",
      "600": "!UCPN_CJK-Medium",
      "700": "!UCPN_CJK-Bold",
      "800": "!UCPN_CJK-Bold",
      "900": "!UCPN_CJK-Bold",
    },
    // // 라틴 (최우선)
    // {
    //   "300": "UbuntuSans-Regular",
    //   "400": "UbuntuSans-Medium",
    //   "500": "UbuntuSans-SemiBold",
    //   "600": "UbuntuSans-Bold",
    //   "700": "UbuntuSans-Bold",
    //   "800": "UbuntuSans-ExtraBold",
    // },
    // // 일본어
    // {
    //   "300": "circle-mplus-1c-Regular",
    //   "400": "circle-mplus-1c-Medium",
    //   "500": "circle-mplus-1c-Medium",
    //   "600": "circle-mplus-1c-Bold",
    //   "700": "circle-mplus-1c-Bold",
    //   "800": "circle-mplus-1c-Heavy",
    // },
    // // 한국어
    // {
    //   "300": ["IBMPlexSansKR", "Pretendard-Regular"],
    //   "400": ["IBMPlexSansKR-Medm", "Pretendard-Medium"],
    //   "500": ["IBMPlexSansKR-SmBld", "Pretendard-SemiBold"],
    //   "600": ["IBMPlexSansKR-Bold", "Pretendard-Bold"],
    //   "700": ["IBMPlexSansKR-Bold", "Pretendard-Bold"],
    //   "800": ["IBMPlexSansKR-Bold", "Pretendard-ExtraBold"],
    // },
    // // 최종 폴백
    // {
    //   "300": "NotoSansCJKjp-Regular",
    //   "400": "NotoSansCJKjp-Medium",
    //   "500": "NotoSansCJKjp-Medium",
    //   "600": "NotoSansCJKjp-Bold",
    //   "700": "NotoSansCJKjp-Bold",
    //   "800": "NotoSansCJKjp-Black",
    // },
  ],
};

const normalize = (name) =>
  String(name ?? "").replace(/^["']|["']$/g, "").trim().toLowerCase();

const toLocalSrc = (entry) =>
  (Array.isArray(entry) ? entry : [entry])
    .map((name) => `local("${name}")`)
    .join(", ");

const allTargets = [...CONFIG.targetFonts, CONFIG.fallbackFamily];
const blockedSet = new Set(allTargets.map(normalize));

// 1. JS 동적 웹폰트(FontFace) 생성 및 등록 차단
if (typeof window.FontFace === "function") {
  window.FontFace = new Proxy(window.FontFace, {
    construct(target, args, newTarget) {
      if (args.length > 0 && blockedSet.has(normalize(args[0]))) {
        args[0] = "__blocked__";
      }
      return Reflect.construct(target, args, newTarget);
    }
  });
}
if (document.fonts && typeof document.fonts.add === "function") {
  const origAdd = document.fonts.add.bind(document.fonts);
  document.fonts.add = (fontFace) => {
    if (fontFace && blockedSet.has(normalize(fontFace.family))) {
      return document.fonts;
    }
    return origAdd(fontFace);
  };
}

// CSS 문자열 생성 (CSS 스펙상 뒤에 선언된 @font-face가 우선하므로 배열 역순 순회)
const buildCssText = () => {
  const rules = [];
  const reversedGroups = [...CONFIG.localFontGroups].reverse();

  for (const family of allTargets) {
    for (const group of reversedGroups) {
      for (const [weight, entry] of Object.entries(group)) {
        rules.push(
          `@font-face{font-family:"${family}";src:${toLocalSrc(entry)};font-weight:${weight};font-display:block;}`
        );
      }
    }
  }

  rules.push(
    `body{font-family:"${CONFIG.fallbackFamily}","Segoe UI Symbol","Segoe UI Emoji",system-ui,sans-serif;}`
  );

  return rules.join("\n");
};

// 스타일 태그 주입 및 CSS 우선순위 유지를 위해 <html> 최하단 고정
const styleEl = document.createElement("style");
styleEl.id = "selective-font-replacer";
styleEl.textContent = buildCssText();

const ensureBottom = () => {
  const root = document.documentElement;
  if (root && root.lastElementChild !== styleEl) {
    root.appendChild(styleEl);
  }
};

const observer = new MutationObserver(ensureBottom);

let retries = 0;
const startObserving = () => {
  if (document.documentElement) {
    ensureBottom();
    // <html> 직계 자식 변경만 감시
    observer.observe(document.documentElement, { childList: true });
  } else if (retries++ < 100) { // 빈 페이지나 특수한 XML 문서에서 무한 대기 방지 (최대 약 1.6초)
    requestAnimationFrame(startObserving);
  }
};
startObserving();
