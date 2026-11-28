"""Consulta e reserva de aulas no portal Elite."""
import argparse
import json
import logging
import os
import sys
import time
from datetime import date, datetime, time as clock_time, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
BASE = "https://qmyvoqeiiimsskjuwwml.supabase.co"
KEY = "sb_publishable_OV2-MInT6PgCVEod8p8TmQ_IUIumvaX"
K3 = "a03d42bf-cabd-4163-9b12-494b59297a47"
ITACORUBI = ("Itacorubi", "96bc8e6e-a9cb-4022-939d-2fdb744e7530")
SANTA_MONICA = ("Santa Monica", "b70b1fb4-670e-46d4-8400-d9456e19dcba")
BARDAL = ("Bardal", "fdb1e6cd-7cdd-477b-a301-fa360afc435c")
UNITS = {1: ITACORUBI, 2: SANTA_MONICA, 3: SANTA_MONICA, 4: SANTA_MONICA}
TZ = ZoneInfo("America/Sao_Paulo")


def request(path, *, params=None, body=None, token=None):
    headers = {"apikey": KEY, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    url = BASE + path
    if params:
        url += "?" + urlencode(params)
    try:
        with urlopen(Request(url, data=data, headers=headers), timeout=12) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"{path} retornou HTTP {error.code}.") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError(f"Falha de rede ou resposta invalida em {path}.") from None


def login():
    load_dotenv(ROOT / ".env")
    email = os.getenv("FTV_EMAIL")
    password = os.getenv("FTV_PASSWORD")
    if not email or not password:
        raise RuntimeError("Preencha FTV_EMAIL e FTV_PASSWORD no .env local.")
    session = request("/auth/v1/token", params={"grant_type": "password"},
                      body={"email": email, "password": password})
    return session["access_token"], session["user"]["id"]


def find_class(target, token, unit, start_time):
    weekday = target.isoweekday()
    unit_name, unit_id = unit
    matches = request("/rest/v1/classes", token=token, params={
        "select": "id,name",
        "unit_id": f"eq.{unit_id}",
        "day_of_week": f"eq.{weekday}",
        "start_time": f"eq.{start_time.isoformat()}",
        "min_level": f"eq.{K3}",
        "deleted_at": "is.null",
    })
    matches = [row for row in matches
               if row["name"].strip().casefold() in {"futevôlei", "futevolei"}]
    if len(matches) != 1:
        raise RuntimeError(f"Esperava uma turma em {unit_name} em {target}; encontrei {len(matches)}.")
    logging.info("Turma encontrada: %s, %s, %s, K3+.", unit_name, target, start_time.strftime("%H:%M"))
    return matches[0]["id"]


def existing_booking(target, class_id, token, user_id):
    students = request("/rest/v1/students", token=token, params={
        "select": "id", "user_id": f"eq.{user_id}", "deleted_at": "is.null",
    })
    if not students:
        raise RuntimeError("Cadastro de aluno nao encontrado na sessao.")
    student_ids = ",".join(row["id"] for row in students)
    bookings = request("/rest/v1/class_bookings", token=token, params={
        "select": "status", "student_id": f"in.({student_ids})",
        "class_id": f"eq.{class_id}", "class_date": f"eq.{target.isoformat()}",
    })
    return next((row["status"] for row in bookings
                 if row["status"] in {"confirmed", "waitlist", "waitlisted"}), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=date.fromisoformat, help="Data da aula avulsa (AAAA-MM-DD).")
    parser.add_argument("--agendado", action="store_true", help="Executa a reserva na virada autorizada.")
    parser.add_argument("--bardal", action="store_true", help="Seleciona a turma K3+ da Bardal, 10:15.")
    parser.add_argument("--reservar", action="store_true", help="Confirma uma reserva avulsa na Bardal.")
    args = parser.parse_args()
    if args.agendado and (args.data or args.bardal or args.reservar):
        parser.error("--agendado deve ser usado sozinho.")
    if args.bardal and not args.data:
        parser.error("--bardal exige --data AAAA-MM-DD.")
    if args.reservar and not args.bardal:
        parser.error("--reservar exige --bardal e --data.")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(
                            ROOT / "aula_ftv.log", encoding="utf-8")])
    now = datetime.now(TZ)
    opening = datetime.combine(now.date(), clock_time.min, TZ)
    if now.hour == 23:
        opening += timedelta(days=1)
    if args.agendado:
        if not opening - timedelta(minutes=2) <= now < opening + timedelta(minutes=5):
            raise RuntimeError("Execucao fora da janela da meia-noite.")
    base_date = opening.date() if args.agendado else now.date()
    target = args.data or base_date + timedelta(days=1)
    unit = BARDAL if args.bardal else UNITS.get(target.isoweekday())
    start_time = clock_time(10, 15) if args.bardal else clock_time(21)
    if args.reservar and datetime.combine(target, start_time, TZ) <= now:
        parser.error("O horario escolhido ja passou.")
    if unit is None:
        logging.info("Nenhuma aula configurada para %s.", target)
        return 0
    token, user_id = login()
    if args.agendado:
        while (remaining := (opening - datetime.now(TZ)).total_seconds()) > 0:
            time.sleep(min(remaining, 1))
    class_id = find_class(target, token, unit, start_time)
    status = existing_booking(target, class_id, token, user_id)
    if status:
        logging.info("Ja existe registro para essa aula: %s.", status)
        return 0 if status == "confirmed" else 1
    if not (args.agendado or args.reservar):
        logging.info("Teste concluido. Nenhuma reserva enviada.")
        return 0

    try:
        result = request("/rest/v1/rpc/book_class", token=token, body={
            "_class_id": class_id, "_class_date": target.isoformat(),
        })
    except RuntimeError:
        if existing_booking(target, class_id, token, user_id) == "confirmed":
            logging.info("Reserva confirmada pela consulta de agendamentos.")
            return 0
        raise
    if result.get("status") != "confirmed":
        raise RuntimeError(f"O portal nao confirmou a reserva (status: {result.get('status')}).")
    logging.info("Reserva confirmada para %s, %s, %s.", unit[0], target, start_time.strftime("%H:%M"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, KeyError, TypeError) as error:
        logging.error("%s", error)
        sys.exit(1)


