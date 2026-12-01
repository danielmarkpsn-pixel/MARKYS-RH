"""Cálculos de indicadores de RH. Sem dependência do Django, para teste isolado."""


def turnover_rate(active_now,hires,separations):
 """Turnover dos últimos 12 meses, em %: desligamentos / headcount médio.

 O headcount de 12 meses atrás é estimado: ativos hoje - admissões + desligamentos no período.
 Retorna None quando não há base de cálculo (headcount médio zero).
 """
 active_start=max(active_now-hires+separations,0)
 average=(active_now+active_start)/2
 if average<=0:
  return None
 return round(separations/average*100,1)


def tenure_months(hire_date,today):
 """Meses completos entre a admissão e hoje (0 se a data for futura)."""
 months=(today.year-hire_date.year)*12+(today.month-hire_date.month)
 if today.day<hire_date.day: months-=1
 return max(months,0)
