// ==UserScript==
// @name         Youtube Tweaks
// @namespace    local
// @version      1.0.1
// @description  자막 위치 고정, 원본 음성 적용, 자막 우선순위 적용
// @author       bluedahlia83
// @match        *://*youtube.com/*
// @run-at       document-start
// @grant        GM_addStyle
// ==/UserScript==

// 자막 위치 고정
GM_addStyle(`
  .ytp-caption-window-container .caption-window {
    bottom: auto !important;
    top: 5%;
    left: 30%;
  }
`);

const PRIORITY = [
  { lang: 'ko', asr: false },
  { lang: 'ko', asr: true },
  { lang: 'ja', asr: false },
  { lang: 'ja', asr: true },
  { lang: 'en', asr: false },
  { lang: 'en', asr: true }
];

const norm = s => (s || '').split('-')[0].toLowerCase();

function getAudioMeta(track) {
  if (!track || typeof track !== 'object') return {};
  if ('isDefault' in track || 'name' in track) return track;
  return Object.values(track).find(v => v && typeof v === 'object' && ('isDefault' in v || 'name' in v)) || track;
}

function syncMedia() {
  const player = document.getElementById('movie_player');
  if (!player?.getPlayerResponse) return;

  const res = player.getPlayerResponse();
  const caps = res?.captions?.playerCaptionsTracklistRenderer?.captionTracks || [];
  const audios = player.getAvailableAudioTracks?.() || [];

  // 1. 오디오: 무조건 오리지널(원본) 음성 선택
  if (audios.length > 1 && player.setAudioTrack) {
    const origAudio = audios.find(t => {
      const meta = getAudioMeta(t);
      const idStr = String(t.id || meta.id || '').toLowerCase();
      const nameStr = String(meta.name || '').toLowerCase();
      return meta.isDefault === true ||
        idStr.includes('original') ||
        nameStr.includes('オリジナル') ||
        nameStr.includes('원본') ||
        nameStr.includes('original');
    }) || audios[0];

    if (origAudio && player.getAudioTrack()?.id !== origAudio.id) {
      player.setAudioTrack(origAudio);
    }
  }

  // 2. 자막: 자막 버튼이 켜져 있고 자막이 존재할 때만 우선순위 적용
  if (!caps.length) return;
  const subBtn = document.querySelector('.ytp-subtitles-button');
  if (subBtn?.getAttribute('aria-pressed') !== 'true') return;

  player.loadModule?.('captions');
  const curCap = player.getOption('captions', 'track');

  let target = null;
  for (const p of PRIORITY) {
    target = caps.find(t => norm(t.languageCode) === p.lang && (t.kind === 'asr') === p.asr);
    if (target) break;
  }

  if (target) {
    if (curCap?.languageCode !== target.languageCode || (curCap?.kind === 'asr') !== (target.kind === 'asr') || curCap?.translationLanguage) {
      player.setOption('captions', 'track', {
        languageCode: target.languageCode,
        kind: target.kind || ''
      });
    }
  } else if (curCap?.translationLanguage?.languageCode !== 'ko') {
    const base = caps.find(t => !t.vssId?.startsWith('t.')) || caps[0];
    player.setOption('captions', 'track', {
      languageCode: base.languageCode,
      translationLanguage: { languageCode: 'ko', languageName: '한국어' }
    });
  }
}

window.addEventListener('yt-navigate-finish', syncMedia);
document.addEventListener('click', e => e.target.closest('.ytp-subtitles-button') && setTimeout(syncMedia, 150));
document.addEventListener('keydown', e => {
  if ((e.key === 'c' || e.key === 'C') && !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName) && !document.activeElement?.isContentEditable) {
    setTimeout(syncMedia, 150);
  }
});
