"""Validate VPN Benchmark 1.1 aggregates offline with Python 3.10 or later."""
import argparse
import csv
import re
import sys
from datetime import date, timedelta
from pathlib import Path

NETWORKS = ('mobile','wifi')
SYSTEMS = ('Android','iOS','Windows','macOS','Linux')
FIELDS = 'service network os start region device os_version client version source checked_at windows times_ms drops retries retry_ok setup_ms'.split()
NUMS = ('drops','retries','retry_ok','setup_ms')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def number(x):
    require(type(x) is str and re.fullmatch('[0-9]{1,10}',x), 'Ожидается целое число')
    return int(x)


def read_csv(path, *, template=False):
    require(path.suffix.lower()=='.csv','Нужен CSV')
    require(path.is_file() and path.stat().st_size<=8_000_000,'Нужен файл до 8 МБ')
    with path.open(encoding='utf-8-sig',newline='') as f:
        parser=csv.reader(f,strict=True)
        header=next(parser,[])
        require(sorted(header)==sorted(FIELDS),'Неверные столбцы CSV')
        rows=[]
        for i,values in enumerate(parser,1):
            require(not template,'Шаблон должен содержать только заголовок')
            require(len(values)==len(header),f'Запись {i} — неверное число полей')
            row=dict(zip(header,values,strict=True))
            for key in NUMS:
                try:
                    row[key]=number(row[key]) if row[key] or key!='setup_ms' else None
                except ValueError as exc:
                    raise ValueError(f'Запись {i}, поле {key} — нужно целое число') from exc
            raw=row['times_ms']
            try:
                row['times_ms']=[number(s) for s in raw.split('|')] if raw else []
            except ValueError as exc:
                raise ValueError(f'Запись {i} — неверный формат times_ms') from exc
            rows.append(row)
    require(template or rows,'Нет заполненных строк')
    return rows


def iso(s):
    require(type(s) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',s),'Неверная дата')
    return date.fromisoformat(s)


def end(start):
    return (iso(start)+timedelta(days=13)).isoformat()


def validate_rows(rows, services=None, today=None, *, allow_fixtures=False):
    today=today or date.today()
    seen=set()
    contexts={}
    def align(key,value):
        require(contexts.setdefault(key,value)==value,'Разные условия, контроль или настройка в одном цикле')
    for i,r in enumerate(rows,1):
        try:
            require(type(r) is dict and set(r)==set(FIELDS),'Состав полей')
            s,n,o,d=(r[k] for k in FIELDS[:4])
            require(type(s) is str and re.fullmatch(r"[a-z][a-z0-9-]{1,29}",s) and (services is None or s in services) and n in NETWORKS and o in SYSTEMS,'Сервис, сеть или ОС')
            require(iso(end(d))<=iso(r['checked_at'])<=today,'Незавершённый цикл или дата проверки')
            key=(o,d,n,s)
            require(key not in seen,'Дубль агрегата')
            seen.add(key)
            for k in ('region','device','os_version','client','version','source'):
                v=r[k]
                require(type(v) is str and re.fullmatch(r'[A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9 ._()+-]{0,47}',v)
                        and v.strip()==v and not re.search(r'\d+\.\d+\.\d+\.\d+',v),k)
                require(not re.search(r'(?i)[a-z0-9-]+\.[a-z]{2,}\b|[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}|[a-z0-9_-]{32,}',v),
                        'Возможный адрес или идентификатор в '+k)
            require(re.fullmatch(r'[a-z][a-z0-9-]{1,39}',r['source']),'source')
            if not allow_fixtures:
                require(r['source']!='fictional' and not r['source'].startswith('synthetic-')
                        and r['region']!='Synthetic' and r['device']!='Simulation'
                        and r['client']!='Simulation','Тестовая серия')
            a=r['windows']
            require(type(a) is str and re.fullmatch('[SFXM]{42}',a),'Нужно 42 окна S F X M')
            t=r['times_ms']
            ok=a.count('S')
            require(type(t) is list and len(t)==ok and all(type(x) is int and 1<=x<=30000 for x in t),'Время успеха')
            require(all(type(r[k]) is int for k in NUMS[:3]),'Нецелый счётчик')
            require(0<=r['drops']<=ok,'Число разрывов')
            require(0<=r['retry_ok']<=r['retries']<=a.count('F'),'Повторы')
            setup=r['setup_ms']
            require(setup is None or (type(setup) is int and 1<=setup<=1209600000),'Настройка')
            require((setup is not None)==bool(ok or r['retry_ok']),'Нет времени настройки до первого успеха')
            if ok and not (r['retry_ok'] and 'F' in a[:a.index('S')]):
                require(setup>=t[0],'Настройка короче первого подключения')
            align((o,d),tuple(r[k] for k in ('region','device','os_version','source','checked_at')))
            align((o,d,n,'control'),tuple(j for j,c in enumerate(a) if c=='X'))
            align((o,d,s,'client'),(r['client'],r['version']))
        except (ValueError,OverflowError) as exc:
            raise ValueError(f'Запись {i}: {exc}') from exc
    for o in SYSTEMS:
        dates=sorted({d for os,d,_,_ in seen if os==o})
        require(all(end(a)<b for a,b in zip(dates,dates[1:])),'Пересечение циклов')
    return sorted(rows,key=lambda r:tuple(r[k] for k in ('start','os','network','service')))


def main():
    parser=argparse.ArgumentParser(description='VPN Benchmark 1.1 · проверка агрегатов CSV')
    parser.add_argument('file',type=Path)
    parser.add_argument('--template',action='store_true',help='Проверить пустую форму без результатов')
    args=parser.parse_args()
    try:
        rows=validate_rows(read_csv(args.file,template=args.template))
    except (OSError,UnicodeError,csv.Error):
        print('Ошибка чтения. Проверьте доступность файла, кодировку UTF-8 и синтаксис CSV.',file=sys.stderr)
        return 1
    except ValueError as exc:
        print('Ошибка проверки.',exc,file=sys.stderr)
        return 1
    if args.template:
        print('OK. Заголовок корректен, записей нет.')
    else:
        valid=[r['windows'].count('S')+r['windows'].count('F') for r in rows]
        print(f'OK. Строк {len(rows)}, действительных первых попыток {sum(valid)}, строк ниже порога 35 из 42 — {sum(v<35 for v in valid)}.')
        print('Подлинность измерений и права на публикацию требуют отдельной проверки.')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
