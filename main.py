# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
from datetime import datetime

import config


def 수면시간_정수(원값):
    if "~" not in 원값:
        return int(원값)

    시작문자열, 종료문자열 = 원값.split("~")
    시작 = datetime.strptime(시작문자열.strip(), "%H:%M")
    종료 = datetime.strptime(종료문자열.strip(), "%H:%M")

    시작분 = 시작.hour * 60 + 시작.minute
    종료분 = 종료.hour * 60 + 종료.minute
    if 종료분 < 시작분:
        종료분 += 24 * 60

    지속분 = 종료분 - 시작분
    if 지속분 % 60 != 0:
        raise ValueError("수면 시간이 정수 시간이 아닙니다")

    return 지속분 // 60


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except FileNotFoundError:
        print("파일을 찾을 수 없습니다: %s" % 경로)
        exit(1)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            if 설정["이름"] == "수면기록":
                값 = 수면시간_정수(원값)
            else:
                값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값]을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] += 값
        결과[분류][1] += 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 숫자를 큰 값부터 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 단위)
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 단위)

    print()
    if len(남김) > 0:
        전체합 = 0
        for 날짜, 분류, 값 in 남김:
            전체합 = 전체합 + 값
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

def 결과_내보내기(묶음, 경로="결과.csv"):
    """분류별 집계 결과를 CSV 파일로 저장한다."""
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰기 = csv.writer(f)
        쓰기.writerow(["분류", "합계", "건수", "최댓값"])
        for 분류, (합계, 건수, 최댓값) in 묶음.items():
            쓰기.writerow([분류, 합계, 건수, 최댓값])
    print("\n%s 파일로 저장했습니다" % 경로)


def 찾기(묶음, 이름, 단위):
    """입력한 분류 하나만 요약해서 찍는다."""
    if 이름 not in 묶음:
        print("'%s' 분류가 없습니다" % 이름)
        return
    합계, 건수, 최댓값 = 묶음[이름]
    print("[%s] 합계 %d %s · 건수 %d건 · 최댓값 %d %s"
          % (이름, 합계, 단위, 건수, 최댓값, 단위))

def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    묶음 = 묶기(남김)
    결과_내보내기(묶음)

    이름 = input("\n찾을 분류 이름 (건너뛰려면 Enter): ").strip()
    if 이름:
        찾기(묶음, 이름, 설정["단위"])



if __name__ == "__main__":
    main()