#!/usr/bin/env python3
"""영문 주간보고 PPTX 검증: 남은 한글, 마스터 로고, 1페이지 결재란, 하단 바 넘침.

사용법: python3 check_report.py Weekly_Report_Dec_W1_Maintenance_EN.pptx
종료코드 0 = 통과, 1 = 고칠 곳 있음. 사진 속 글자는 검사하지 않는다.
"""
import re
import sys
import zipfile

# 템플릿 좌표(EMU). 템플릿이 바뀌면 SKILL.md와 함께 고친다.
LOGO_X = 7_524_328          # 마스터의 DAEHA 로고 x 위치
LOGO_TOL = 200_000
BOTTOM_BAR_Y = 6_550_000    # 하단 남색 바 시작 y
APPROVAL_WORDS = ("Prepared", "Reviewed", "Approved")

HANGUL = re.compile(r"[가-힣ᄀ-ᇿ㄰-㆏]+")
TEXT = re.compile(r"<a:t>([^<]*)</a:t>")
PIC = re.compile(r"<p:pic>.*?</p:pic>", re.S)
OFF_EXT = re.compile(r'<a:off x="(-?\d+)" y="(-?\d+)"/>\s*<a:ext cx="(\d+)" cy="(\d+)"/>')


def slide_no(name):
    return int(re.search(r"(\d+)\.xml$", name).group(1))


def main(path):
    problems = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        slides = sorted((n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=slide_no)

        for s in slides:
            xml = z.read(s).decode("utf-8")
            left = [t for t in TEXT.findall(xml) if HANGUL.search(t)]
            if left:
                problems.append(f"{s}: 한글 {len(left)}곳 남음 -> " + " | ".join(left[:5]))
            for pic in PIC.findall(xml):
                m = OFF_EXT.search(pic)
                if m:
                    y, cy = int(m.group(2)), int(m.group(4))
                    if y + cy > BOTTOM_BAR_Y:
                        problems.append(f"{s}: 사진 하단({y + cy:,})이 하단 바({BOTTOM_BAR_Y:,})를 넘음")

        for m in (n for n in names if re.match(r"ppt/slideMasters/slideMaster\d+\.xml$", n)):
            xml = z.read(m).decode("utf-8")
            for pic in PIC.findall(xml):
                off = OFF_EXT.search(pic)
                if off and abs(int(off.group(1)) - LOGO_X) < LOGO_TOL:
                    problems.append(f"{m}: 우측 상단 로고 이미지가 남아 있음")

        if slides:
            first = z.read(slides[0]).decode("utf-8")
            missing = [w for w in APPROVAL_WORDS if w not in first]
            if missing:
                problems.append(f"{slides[0]}: 결재란 없음 ({', '.join(missing)})")

    if problems:
        print("고칠 곳:")
        for p in problems:
            print(" -", p)
        return 1
    print(f"통과: 슬라이드 {len(slides)}장, 남은 한글 0, 마스터 로고 없음, 결재란 있음")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
