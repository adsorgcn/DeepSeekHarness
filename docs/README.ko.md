# 영원한 기억

> **Mem-Forever · 세션 횡단 · 모델 횡단 · 도구 횡단**
> iLang 프로토콜로 구축된 AI 영구 기억 레이어.

[![License](https://img.shields.io/badge/license-MIT-d4a858?style=flat-square)](../LICENSE)
[![Protocol](https://img.shields.io/badge/protocol-iLang_v5.0-d4a858?style=flat-square)](https://ilang.ai)

[English](../README.md) | [中文](README.zh.md) | [日本語](README.ja.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

> 이 페이지는 첫 화면만 다룹니다. 설치 방법, 에이전트가 하는 일, 측정 결과를 담은 엔지니어링 북은 [README.md](../README.md)(영어)와 [README.zh.md](README.zh.md)(중국어)입니다. 둘 중 하나를 아무 AI 에이전트에 복사하면 그대로 실행할 수 있습니다.

---

## 개요

모든 AI 도구는 세션이 끝나면 당신을 잊는다. **Mem-Forever**는 Git 기반 기억 레이어로, 모든 AI 도구가 당신을 영구적으로 기억하게 한다.

컨텍스트 윈도우는 잊는다. **Mem-Forever는 잊지 않는다**.

---

## 왜

| | |
|---|---|
| **영구** | 하나의 기억이 모든 세션과 모델 전환을 넘어 존속. |
| **휴대** | `soul/`, `memory/`, `handoff/`의 일반 Markdown. `git diff` 추적 가능. 벤더 종속 없음. |
| **자동** | AI가 대화에서 프로필을 자동 구축. 양식 작성 불필요. |
| **비공개** | 당신의 저장소, 당신의 데이터. 서버 없음, 계정 없음. |

**사이트 만들기:** 이 저장소는 DeepSeek Harness용 iLang DSH 툴킷이기도 하다. 공식 플러그인은 기본으로 들어 있지 않고 npm에서 설치하는데, DSH가 먼저 물어보고 당신이 동의해야 설치한다. 다섯 번째 공식 플러그인은 Template Copy(npm 패키지 `tplcopy`)다. "建站"(중국어로 '사이트를 만들다')이라고 말하고 원하는 사이트를 알려 주면, 자체 제작한 Astro 템플릿 서른여섯 종(AI 도구 소개 사이트, SaaS 공식 사이트, 블로그·매거진, 온라인 강의, 제품 문서, 온라인 쇼핑몰부터 법률사무소, 공장, 병원, 호텔, 미술관, 팟캐스트, 비영리단체, 개인 이력 사이트까지) 가운데 하나를 골라 무엇을 왜 골랐는지 설명하고 라이브 데모를 보여 준다. 가져오는 것은 당신이 좋다고 한 다음이다. 당신이 정한 폴더에 복사해 사이트 이름과 실제 콘텐츠로 바꾼 뒤, 당신 컴퓨터에서 미리 보기를 보여 준다. 글꼴, 스크립트, 이미지는 외부 서버에서 불러오지 않는다. 미리 보기를 확인하고 공개하기로 했다면 Cloudflare에서 직접 토큰을 만들어 환경 변수로 설정하고, 다 됐다고 말해 주면 된다. 그제야 플러그인이 사이트를 당신의 Cloudflare 계정에 배포한다. 토큰은 플러그인을 거치지 않는다. 템플릿과 데모: <https://templatecopy.com/>

---

## 설정 (몇 초)

**1단계** &ensp; **"Use this template"** → **Create a new repository** → **Private** 설정.

**2단계** &ensp; 2단계는 없다.

---

## 라이선스

MIT

---

<sub><a href="https://ilang.ai">iLang Protocol</a> · 인공지능의 네이티브 언어</sub>
