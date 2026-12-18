# Sunshine Mono 0.5.2 — macOS 형식(NFD) 한글 조합

[이슈 #1](https://github.com/bryannamd/sunshine-mono/issues/1)을 고친다. macOS는 파일·폴더 이름을 NFD로 저장한다. NFD에서는 `한`이 초성 `ᄒ`, 중성 `ᅡ`, 종성 `ᆫ` 세 글자로 나뉜다. 0.5.1까지는 이 낱자를 완성형으로 합치는 규칙이 폰트에 없었다. 그래서 CoreText(macOS 글자 조합 엔진)를 쓰는 터미널에서 `ㅇ ㅁ ㅈ`처럼 낱자가 흩어져 보였다.

## 원인

- 폰트에는 한글 낱자(U+1100~11FF)와 완성형 11,172자가 모두 있다.
- GSUB에 한글 스크립트(`hang`)와 낱자 조합 규칙이 없다. Source Han Sans를 병합하면서 빠졌다.
- HarfBuzz는 폰트 규칙 없이도 NFD를 정규화해서 합친다. CoreText는 정규화하지 않고 폰트 규칙에 맡긴다. 그래서 macOS에서만 증상이 드러났다.

## 수정

- 모든 스크립트가 함께 쓰는 기존 `ccmp` 기능 끝에 합자 규칙 하나를 붙였다. 별도의 `hang` 스크립트는 만들지 않았다. `hang` 스크립트를 따로 두면 CoreText가 한글 뒤에 오는 `->`·`!=` 같은 Fira Code 리거처를 적용하지 않았기 때문이다.
- 규칙은 초성+중성(+종성) 낱자열을 이미 있는 완성형 글리프로 바꾼다. 현대 한글 11,172자 전부가 대상이다.
- `가`+`ᆨ`처럼 받침 없는 완성형 뒤에 종성 낱자가 오는 형태도 `각`으로 합친다(10,773자). 유니코드에서 같은 글자로 정의된 형태이고, Apple SD 산돌고딕 Neo와 Sarasa Mono K도 이렇게 합친다.
- 배포 스크립트(`release_sunshine.py`)가 0.5.2부터 모든 스크립트의 `ccmp`에 위 규칙이 빠짐없이 있는지 검사한다. 이후 버전에서 병합 과정에 규칙이 빠지면 배포가 멈춘다.
- 외곽선, 글자 폭, 힌팅, 기존 기능과 Fira Code 리거처는 바꾸지 않았다. 빌드 스크립트가 두 가지를 검사한다. GSUB 밖의 표는 0.5.1과 바이트가 같다(`head`는 파일 체크섬만 다르다). GSUB도 추가한 규칙을 빼면 0.5.1과 바이트가 같다.
- 옛한글 낱자와 확장 낱자(U+A960~, U+D7B0~)는 대상이 아니다.

## 비슷한 오류 조사

폰트에 있는 글자 중 NFD로 바꾸면 코드포인트가 달라지는 글자를 모두 CoreText로 NFC와 비교했다.

- 라틴·그리스·키릴 강세 글자와 기호 857자는 NFD도 NFC와 같은 모양, 같은 폭으로 그려진다. 826자는 같은 글리프로 합쳐지고, 31자는 기본 글자와 결합 부호가 같은 폭으로 겹쳐 그려진다.
- `〈`(U+2329)와 `〉`(U+232A)는 NFD 대응 글자(U+3008·U+3009)가 폰트에 없어 다른 폰트로 대체된다. 거의 쓰지 않는 옛 기호라 이번 범위에서 제외했다.
- 폰트에 가나·한자가 없어 일본어 탁점 조합 같은 문제는 해당하지 않는다.

## 재현과 검증

```sh
.venv/bin/python scripts/build_jamo_compose.py
swift -module-cache-path /private/tmp/sunshine-swift-cache scripts/proof_jamo_compose.swift
swift -module-cache-path /private/tmp/sunshine-swift-cache scripts/proof_jamo_compose.swift fonts/releases/0.5.1
```

- `jamo-compose-coretext-verification.json`: CoreText에서 NFD 11,172자와 완성형+종성 10,773자가 NFC와 같은 글리프 하나, 같은 폭으로 그려지는지 검사한다. 한글 뒤에 오는 리거처가 0.5.1과 같은 글리프로 그려지는지도 본다. 두 굵기 모두 모든 항목이 통과했다. 같은 검사에서 0.5.1은 0자가 통과하고 실패 코드로 끝난다.
- `jamo-compose-verification.json`: 추가한 합자 수, 다른 표와 기존 기능 보존 검사.
- `jamo-compose-release-verification.json`: 한글·ASCII 전수 엄격 렌더링, 기존 리거처와 배포 형식 검사.

Ghostty 화면에서 0.5.2를 설치해 확인했다. NFD 한글(`한글`)과 완성형+종성(`가`+`ᆨ`)이 모두 한 글자로 붙어 보였다. Rex 화면은 확인하지 않았다. Rex도 Ghostty 엔진을 쓰므로 같은 결과를 기대한다.

## 라이선스

Iosevka·Source Han Sans·Fira Code 기반. SIL OFL 1.1. 세 원천 폰트의 저작권과 라이선스를 폰트 메타데이터 및 배포물에 보존한다.
