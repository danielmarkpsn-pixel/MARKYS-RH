"""Leitura de planilhas CSV de colaboradores. Sem dependência do Django, para teste isolado."""
import csv
import io
import unicodedata
from datetime import datetime

MAX_FILE_BYTES=1024*1024
MAX_ROWS=500

# Nome normalizado de coluna -> campo interno. Aceita variações comuns em português.
HEADER_ALIASES={
 "matricula":"employee_number","codigo":"employee_number","re":"employee_number",
 "nome":"full_name","nome completo":"full_name","colaborador":"full_name",
 "cpf":"cpf",
 "email":"email","e-mail":"email",
 "cargo":"job_title","funcao":"job_title",
 "departamento":"department","setor":"department",
 "unidade":"unit","filial":"unit",
 "admissao":"hire_date","data de admissao":"hire_date",
 "nascimento":"birth_date","data de nascimento":"birth_date",
 "jornada semanal":"weekly_hours","jornada semanal (h)":"weekly_hours","jornada":"weekly_hours",
}
REQUIRED_FIELDS=("employee_number","full_name")


def normalize_header(value):
 text=unicodedata.normalize("NFKD",str(value or "").strip().lower())
 return "".join(ch for ch in text if not unicodedata.combining(ch))


def parse_date(value):
 """Aceita dd/mm/aaaa ou aaaa-mm-dd. Retorna ISO (aaaa-mm-dd) ou levanta ValueError."""
 text=str(value or "").strip()
 for fmt in ("%d/%m/%Y","%Y-%m-%d"):
  try: return datetime.strptime(text,fmt).date().isoformat()
  except ValueError: continue
 raise ValueError("Data inválida. Use dd/mm/aaaa.")


def parse_decimal_text(value):
 """Converte '44,5' em '44.5' (formato brasileiro)."""
 text=str(value or "").strip().replace(",",".")
 float(text)
 return text


def decode_csv(raw):
 try: return raw.decode("utf-8-sig")
 except UnicodeDecodeError: return raw.decode("latin-1")


def read_employee_rows(raw):
 """Retorna (linhas, erro_de_arquivo). Cada linha: {"line":n,"data":{campo:valor},"errors":{campo:msg}}."""
 if len(raw)>MAX_FILE_BYTES:
  return [],"Arquivo acima de 1 MB. Divida a planilha em partes menores."
 text=decode_csv(raw)
 if not text.strip():
  return [],"O arquivo está vazio."
 first_line=text.splitlines()[0]
 delimiter=";" if first_line.count(";")>=first_line.count(",") else ","
 reader=csv.reader(io.StringIO(text),delimiter=delimiter)
 try: header=next(reader)
 except StopIteration: return [],"O arquivo está vazio."
 columns=[HEADER_ALIASES.get(normalize_header(name)) for name in header]
 present={name for name in columns if name}
 missing=[name for name in REQUIRED_FIELDS if name not in present]
 if missing:
  labels={"employee_number":"Matrícula","full_name":"Nome"}
  return [],"Colunas obrigatórias ausentes: "+", ".join(labels[name] for name in missing)+"."
 rows=[]
 for offset,cells in enumerate(reader,start=2):
  if not any(str(cell).strip() for cell in cells):
   continue
  if len(rows)>=MAX_ROWS:
   return [],f"A planilha tem mais de {MAX_ROWS} linhas. Divida em partes menores."
  data={};errors={}
  for field,cell in zip(columns,cells):
   cell=str(cell).strip()
   if not field or not cell: continue
   try:
    if field in ("hire_date","birth_date"): cell=parse_date(cell)
    elif field=="weekly_hours": cell=parse_decimal_text(cell)
   except ValueError:
    errors[field]="Valor inválido."
    continue
   data[field]=cell
  rows.append({"line":offset,"data":data,"errors":errors})
 if not rows:
  return [],"A planilha não tem linhas de colaboradores."
 return rows,None
