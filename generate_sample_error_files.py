from __future__ import annotations

from pathlib import Path

import pandas as pd

from datasis_checker import CSV_ENCODING


OUTPUT_DIR = Path("sample_error_cases_web_100")


def ids() -> list[str]:
    return [f"T{i:03d}" for i in range(1, 101)]


def write_csv(name: str, rows: list[dict], columns: list[str]) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(OUTPUT_DIR / name, index=False, encoding=CSV_ENCODING)


def make_all_sample() -> None:
    columns = ["id", "wlast", "wr", "wstartdate", "wshhmm", "wenddate", "whhmm", "time1", "time2", "time3", "time4", "wque_freq", "wattempt"]
    rows = []
    for sample_id in ids():
        rows.append(
            {
                "id": sample_id,
                "wlast": "1",
                "wr": "0",
                "wstartdate": "20260313",
                "wshhmm": "151000",
                "wenddate": "20260313",
                "whhmm": "153000",
                "time1": "1",
                "time2": "0",
                "time3": "1",
                "time4": "0",
                "wque_freq": "1",
                "wattempt": "1",
            }
        )
    rows[0]["id"] = ""
    rows[1]["wlast"] = ""
    rows[2]["wr"] = ""
    rows[3]["time2"] = ""
    rows[4]["wque_freq"] = ""
    rows[5]["wattempt"] = ""
    rows[6]["whhmm"] = "154000"
    rows[6]["wenddate"] = ""
    rows[7]["wenddate"] = "20260313"
    rows[7]["wshhmm"] = ""
    rows[8]["wshhmm"] = "151000"
    rows[8]["wstartdate"] = ""
    rows[9]["wstartdate"] = ""
    rows[9]["whhmm"] = "153000"
    write_csv("TEST_網調_全部樣本.csv", rows, columns)


def make_duration() -> None:
    columns = ["id", "wlast", "wr", "wendtime", "wque_long", "wbreak_que", "wbreak_num"]
    rows = []
    for sample_id in ids():
        rows.append(
            {
                "id": sample_id,
                "wlast": "1",
                "wr": "0",
                "wendtime": "20260313151845",
                "wque_long": "5.5",
                "wbreak_que": "",
                "wbreak_num": "",
            }
        )
    rows[0]["id"] = ""
    rows[1]["wbreak_num"] = "1"
    rows[1]["wbreak_que"] = ""
    rows[2]["wbreak_que"] = "Q3"
    rows[2]["wque_long"] = ""
    rows[3]["wque_long"] = "5.0"
    rows[3]["wendtime"] = ""
    rows[4]["wendtime"] = ""
    rows[4]["wbreak_que"] = "Q4"
    rows[5]["wlast"] = "1"
    rows[5]["wque_long"] = ""
    rows[6]["wlast"] = "3"
    rows[6]["wbreak_num"] = "2"
    rows[7]["wlast"] = "3"
    rows[7]["wbreak_que"] = "Q7"
    write_csv("TEST_網調_問卷填答時長.csv", rows, columns)


def make_login_count() -> None:
    columns = ["id", "wlast", "wr", "wque_freq"]
    rows = []
    for sample_id in ids():
        rows.append({"id": sample_id, "wlast": "1", "wr": "0", "wque_freq": "1"})
    rows[0]["id"] = ""
    rows[1]["wlast"] = ""
    rows[2]["wr"] = ""
    rows[3]["wque_freq"] = ""
    write_csv("TEST_網調_問卷登入次數.csv", rows, columns)


def make_item_time() -> None:
    columns = ["id", "wlast", "wr", "wendtime", "VQ1", "VQ2", "VQ3"]
    rows = []
    for sample_id in ids():
        rows.append({"id": sample_id, "wlast": "1", "wr": "0", "wendtime": "20260313151845", "VQ1": "3", "VQ2": "5", "VQ3": ""})
    rows[0]["id"] = ""
    rows[1]["wlast"] = "1"
    rows[1]["wendtime"] = ""
    rows[2]["wlast"] = "2"
    rows[2]["VQ1"] = ""
    rows[3]["wlast"] = "3"
    rows[3]["VQ2"] = "8"
    rows[4]["wlast"] = "3"
    rows[4]["VQ1"] = "1"
    write_csv("TEST_網調_單題填答時長.csv", rows, columns)


def make_nonresponse() -> None:
    columns = ["id", "wlast", "wr", "VQ1_99", "VQ2_99", "wtotal"]
    rows = []
    for sample_id in ids():
        rows.append({"id": sample_id, "wlast": "1", "wr": "0", "VQ1_99": "1", "VQ2_99": "0", "wtotal": "1"})
    rows[0]["id"] = ""
    rows[1]["wtotal"] = ""
    rows[2]["VQ1_99"] = "1"
    rows[2]["VQ2_99"] = "1"
    rows[2]["wtotal"] = "1"
    rows[3]["VQ1_99"] = "2"
    rows[3]["VQ2_99"] = "3"
    rows[3]["wtotal"] = "4"
    write_csv("TEST_網調_無反應選項次數.csv", rows, columns)


def main() -> None:
    make_all_sample()
    make_duration()
    make_login_count()
    make_item_time()
    make_nonresponse()
    print(f"created {len(list(OUTPUT_DIR.glob('*.csv')))} files in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
