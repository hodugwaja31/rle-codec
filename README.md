# RLE 압축·해제 도구

연속으로 같은 바이트가 나올 때 **반복 횟수 + 바이트**로 저장하는 파이썬 무손실 압축 예제야. 텍스트뿐 아니라 바이너리 파일도 처리해. 외부 패키지가 필요 없어.

## 실행 (Python 3.9 이상)

```sh
python rle.py compress input.txt input.rle
python rle.py decompress input.rle restored.txt
python rle.py decompress input.rle restored-limited.txt --max-output 10485760
python -m unittest -v
```

Windows에서 `python` 대신 `py`를 써도 돼. 기존 파일을 덮어쓰지 않으니 출력 이름은 새 이름으로 지정해.

## 동작 원리와 파일 형식

- 예: `AAABB` → `(3, A) (2, B)` → 해제하면 `AAABB`.
- 파일은 ASCII 헤더 `RLE1` 4바이트로 시작하고, 이후 `[반복 횟수 1바이트][값 1바이트]`가 반복돼. 255번을 넘는 연속 구간은 여러 쌍으로 나눠. 빈 파일이면 헤더만 남아.
- 연속 구간이 많아야 이득이 있어. 예를 들어 `A` 100개는 헤더 포함 6바이트지만, `ABCD`는 12바이트로 커져.
- 자체 학습용 형식이므로 BMP RLE 등과 호환되지 않아. 체크섬이 없어 정상적인 쌍 형태로 바뀐 데이터 손상은 탐지할 수 없어. 모르는 파일을 복원할 땐 `--max-output`으로 최대 바이트 수를 설정할 수 있어.

개념 참고: [한국정보통신기술협회(TTA) 정보통신용어사전](https://terms.tta.or.kr/dictionary/dictionaryView.do?word_seq=054718-1)
