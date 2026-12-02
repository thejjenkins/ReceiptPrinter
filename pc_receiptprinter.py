import logging
import re
import textwrap
import time
from datetime import datetime, date
from typing import Any

import emoji
import requests
from escpos.printer import Network

WIDTH = 48  # Font A columns on 80mm paper
HEADER = re.compile(r"^\s*<([^>]*)>\s*(.*)$", re.S) # Anything in angle brackets at the start of the message is treated as a header, e.g. "<Header> Body"
ASCII = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", " ": " "})
TIME = "080000" # 8:00:00 AM

token = "insert-token-here"
bible = {"X-YVP-App-Key": "insert-API-key-here"}

log = logging.getLogger("receiptprinter")

def slip(text: str, sender: str, sent_at: datetime) -> list[str]:
	"""The lines of one Slip: Header + time, rule, Body, rule, Sender."""
	text = emoji.replace_emoji(text, lambda _, d: "[" + d["en"].strip(":").replace("_", " ") + "]")
	text = text.translate(ASCII)
	header, body = "NOTE", text
	m = HEADER.match(text)
	if m:
		header, body = m[1].strip() or "NOTE", m[2]
	header = "\n".join(textwrap.wrap(header, WIDTH // 2))  # double width: 24 cols per line
	when = f"{sent_at:%a} {sent_at.day} {sent_at:%b} {sent_at.hour % 12 or 12}:{sent_at:%M} {sent_at:%p}"
	wrapped = [
		line
		for para in body.split("\n")
		for line in textwrap.wrap(para, WIDTH, break_on_hyphens=False) or [""]
	]
	rule = "-" * WIDTH
	return [header, rule, *wrapped, rule, f"{sender}", when]

def print_slip(ip: str, lines: list[str]) -> None:
	p = Network(ip)
	try:
		p.set(align = "center", bold=True, double_width=True, double_height=True)
		p.textln(lines[0])
		p.set(align = "left", bold=False, normal_textsize = True)
		for line in lines[1:-2]:
			p.textln(line)
		p.set(align="center")
		p.textln(lines[-2])
		p.textln(lines[-1])
		p.cut()
	finally:
		p.close()

def get_votd() -> tuple[list[tuple[str, str]], str]:
	day = date.today().timetuple().tm_yday
	bible_id_paths = {"AMP": 1588, "TPT": 1849}

	votd_url = f"https://api.youversion.com/v1/verse-of-the-days/{day}"
	response = requests.get(votd_url, headers=bible)
	passage_id = response.json().get("passage_id")

	translations, verses = [], []
	for translation, id in bible_id_paths.items():
		verse_url = f"https://api.youversion.com/v1/bibles/{id}/passages/{passage_id}"
		response = requests.get(verse_url, headers=bible)
		verse = response.json().get("content")
		reference = response.json().get("reference")
		verses.append(verse)
		translations.append(translation)
	
	return list(zip(verses, translations)), reference

def bible_slip(reference: str, verses_and_translations: list[tuple[str, str]], date: str) -> tuple[list[str], list[str]]:
	version0 = verses_and_translations[0][0]
	translation0 = verses_and_translations[0][1]
	version1 = verses_and_translations[1][0]
	translation1 = verses_and_translations[1][1]
	version0 = version0.translate(ASCII)
	version1 = version1.translate(ASCII)
	rule = "-" * WIDTH
	wrapped0 = [
		line
		for para in version0.split("\n")
		for line in textwrap.wrap(para, WIDTH, break_on_hyphens=False) or [""]
	]
	wrapped1 = [
		line
		for para in version1.split("\n")
		for line in textwrap.wrap(para, WIDTH, break_on_hyphens=False) or [""]
	]
	single_lines = [reference, rule, translation0, rule, translation1, rule, date]
	multi_lines = [[*wrapped0], [*wrapped1]]
	return single_lines, multi_lines

def print_bible_slip(ip, single_lines: list[str], multi_lines: list[list[str]]):
	p = Network(ip)
	try:
		p.set(align = "center", bold=True, double_width=True, double_height=True)
		p.textln(single_lines[0])
		p.set(bold=False, normal_textsize = True)
		p.textln(single_lines[1])
		p.textln(single_lines[2])
		p.set(align="left")
		for line in multi_lines[0]:
			p.textln(line)
		p.set(align="center")
		p.textln(single_lines[3])
		p.textln(single_lines[4])
		p.set(align="left")
		for line in multi_lines[1]:
			p.textln(line)
		p.textln(single_lines[5])
		p.set(align="center")
		p.textln(single_lines[6])
		p.cut()
	finally:
		p.close()

def main() -> None:
	logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
	api = f"https://api.telegram.org/bot{token}/"
	ip = "192.168.1.87"
	senders = {9876543210: "Person1", 1234567890: "Person2"}

	def call(method: str, **params: Any) -> Any:
		body = requests.post(api + method, json=params, timeout=40).json()
		if not body.get("ok"):
			raise RuntimeError(f"{method}: {body.get('description')}")
		return body["result"]

	offset = None
	log.info("Listening for messages")
	while True:
		if datetime.now().strftime("%H%M%S") == TIME:
			verses_and_translations, reference = get_votd()
			single_lines, multi_lines = bible_slip(reference, verses_and_translations, datetime.now().strftime("%B %d, %Y"))
			print_bible_slip(ip, single_lines, multi_lines)
		try:
			updates = call("getUpdates", offset=offset, timeout=30, allowed_updates=["message"])
		except Exception as e:  # never log the request URL: it holds the token
			log.warning("Telegram: %s", e if isinstance(e, RuntimeError) else type(e).__name__)
			time.sleep(15)
			continue
		for update in updates:
			offset = update["update_id"] + 1
			msg = update.get("message", {})
			user = msg.get("from", {})
			if ("text" not in msg) or (user.get("id") not in senders):
				continue
			try:
				print_slip(ip, slip(msg["text"], senders[user["id"]], datetime.fromtimestamp(msg["date"])))
			except Exception as e:
				log.warning("Print Failure: %r", e)
				try:
					call("sendMessage", chat_id=msg["chat"]["id"],
						 text=f"⚠️ Didn't print ({type(e).__name__}). Resend when it's fixed.")
				except Exception as e:
					log.warning("Could not reply: %s", type(e).__name__)

if __name__ == "__main__":
	try:
		main()
	except KeyboardInterrupt:
		pass