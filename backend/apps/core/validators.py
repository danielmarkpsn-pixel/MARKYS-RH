"""Validações de documentos brasileiros e utilitários de exportação segura.

Este módulo não depende do Django para que a lógica possa ser testada isoladamente.
"""


def only_digits(value):
 return "".join(ch for ch in str(value or "") if ch.isdigit())


def _check_digit(numbers,weights):
 total=sum(number*weight for number,weight in zip(numbers,weights))
 remainder=total%11
 return 0 if remainder<2 else 11-remainder


def is_valid_cpf(value):
 """Valida CPF pelos dígitos verificadores. Rejeita sequências repetidas (111.111.111-11)."""
 digits=[int(ch) for ch in only_digits(value)]
 if len(digits)!=11 or len(set(digits))==1:
  return False
 first=_check_digit(digits[:9],range(10,1,-1))
 second=_check_digit(digits[:10],range(11,1,-1))
 return digits[9]==first and digits[10]==second


def is_valid_cnpj(value):
 """Valida CNPJ numérico pelos dígitos verificadores. Rejeita sequências repetidas."""
 digits=[int(ch) for ch in only_digits(value)]
 if len(digits)!=14 or len(set(digits))==1:
  return False
 weights_first=[5,4,3,2,9,8,7,6,5,4,3,2]
 weights_second=[6]+weights_first
 first=_check_digit(digits[:12],weights_first)
 second=_check_digit(digits[:13],weights_second)
 return digits[12]==first and digits[13]==second


def is_valid_cpf_or_cnpj(value):
 digits=only_digits(value)
 if len(digits)==11:
  return is_valid_cpf(digits)
 if len(digits)==14:
  return is_valid_cnpj(digits)
 return False


def format_cpf(value):
 digits=only_digits(value)
 if len(digits)!=11:
  return str(value or "")
 return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def mask_cpf(value):
 """Mascara o CPF para perfis sem acesso a dados pessoais completos: ***.456.789-**."""
 digits=only_digits(value)
 if len(digits)!=11:
  return ""
 return f"***.{digits[3:6]}.{digits[6:9]}-**"


_FORMULA_PREFIXES=("=","+","-","@","\t","\r")


def csv_safe(value):
 """Neutraliza injeção de fórmulas em planilhas (CSV injection).

 Células de texto iniciadas por =, +, -, @, tab ou retorno de carro podem ser executadas como
 fórmula por Excel/LibreOffice. O prefixo apóstrofo força a interpretação como texto.
 Números reais (int/float/Decimal) não são alterados.
 """
 if value is None:
  return ""
 if isinstance(value,(int,float)) and not isinstance(value,bool):
  return value
 text=str(value)
 if text.startswith(_FORMULA_PREFIXES):
  return "'"+text
 return text
