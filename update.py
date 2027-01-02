"""매일 자동으로 실행되는 갱신. 사람이 할 일은 없다.  --offline: 수집 없이 저장된 자료로 화면만 다시 만든다."""
import os, sys
from datetime import datetime, timezone
from pilot import build, cal, fetch, liquidity, store, watch
KO = {0: '현금', 1: '1배', 1.5: '1.5배', 2: '2배', 2.25: '2.25배', 3: '3배'}

def main():
    now = datetime.now(timezone.utc); raw = store.load(); z = store.rows('z7')
    if '--offline' in sys.argv:
        target = max(raw['ndx']); rep = [dict(name=n, ok=True, last=d, source='저장값', note='') for n, d in (('나스닥100', max(raw['ndx'])), ('VIX', max(raw['vix'])), ('QQQ', max(raw['QQQ'])), ('QLD', max(raw['QLD'])), ('TQQQ', max(raw['TQQQ'])), ('미국 국채 금리', max(raw['rates'])), ('연준 대차대조표', max(raw['fed'])), ('S&P 500', raw['sp500_w'][-1]['date']), ('SOXX', raw['soxx_w'][-1]['date']), ('달러·금', raw['assets_m'][-1]['month']), ('하이일드 스프레드', raw['hy'][-1]['date']), ('유동성 지표', z[-1]['month']))]
    else:
        target, rep = fetch.update(raw, now); rep.append(liquidity.update(z, raw, target))
        store.dump(raw); store.save('z7', list(z[0]), [list(r.values()) for r in z])
        # 참고용 기록이다. 여기서 무슨 일이 생겨도 배율 판정과 갱신은 계속한다
        try:
            w = store.rows('watch'); n = len(w); note = watch.update(w, z, raw, now.isoformat(timespec='minutes'))
            if len(w) > n: store.save('watch', watch.HEAD, [[r[k] for k in watch.HEAD] for r in w])
            if note: print('  월말 기록:', note)
        except Exception as e: print('  월말 기록 실패:', type(e).__name__, e)
    data, fresh = build.build(raw, target, rep, now)
    s = data['signal']; print(f"기준 {s['date']} / 직투 {KO[s['direct']]} / ISA {KO[s['isa']]} / 정상 {data['ok']} {data['waiting'] or ''}")
    for r in rep: print('  ', '정상' if r['ok'] else '확인', r['name'], r['last'], r['source'], r['note'])
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        with open(out, 'a', encoding='utf-8') as f:
            changed = bool(fresh) and (s['direct'] != s['prev'] or s['isa'] != s['prev_isa'])
            f.write(f"changed={'yes' if changed else 'no'}\n")
            f.write(f"title=[배율 변경] 직투 {KO[s['prev']]} → {KO[s['direct']]} · ISA {KO[s['prev_isa']]} → {KO[s['isa']]}\n")
            f.write(f"body={s['date']} 종가 판정, {s['exec']} 미국 종가에 적용. 이유: {s['why']}\n")
            # 마감 후 12시간이 지나도 판정이 없으면 실행을 실패로 표시해 GitHub가 메일을 보내게 한다
            hours = (now - cal.close_time(target)).total_seconds()/3600
            f.write(f"stale={'yes' if not data['ok'] and hours > 12 else 'no'}\n")
if __name__ == '__main__': main()
