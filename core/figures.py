"""Plotly figures shared by the dashboard, the PDF report and the README, so all three always show the same picture."""
import plotly.graph_objects as go
INK, MUTED, GRID = '#23233A', '#5F6178', '#D9DBE6'
NIGHT, DAY, FREE, CONTROL = '#3D37C9', '#E39A00', '#D03A7A', '#7C8095'   # colour follows the thing, never its rank
GOOD, BAD = '#0A7D33', '#C22338'                                          # only for gain and loss

def inr(v, d=0): return ('−' if v < 0 else '') + '₹' + f'{abs(v):,.{d}f}'
def lakh(v, d=2): return ('−' if v < 0 else '+') + '₹' + f'{abs(v)/1e5:.{d}f} lakh'

def base(f, h=320, **m):
    f.update_layout(height=h, margin=dict(l=8, r=8, t=8, b=8) | m, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Anek Latin, sans-serif', size=14, color=INK), showlegend=False,
                    hoverlabel=dict(bgcolor='white', font=dict(size=14, family='Anek Latin, sans-serif')), bargap=.42)
    f.update_xaxes(automargin=True, showgrid=False, zeroline=False, linecolor=GRID, tickfont_color=MUTED, title_font=dict(color=MUTED, size=14)); f.update_yaxes(automargin=True, gridcolor=GRID, zerolinecolor='#A9ACBF', tickfont_color=MUTED, title_font=dict(color=MUTED, size=14))
    return f

def note(f, x, y, t, **k): f.add_annotation(**(dict(x=x, y=y, text=t, showarrow=False, font=dict(color=INK, size=13)) | k))

def breakeven(cities, per_night, line_now, line_fee):
    f = go.Figure(go.Bar(y=cities, x=per_night, orientation='h', marker_color=NIGHT, text=[f'{v:.0f}' for v in per_night], textposition='inside', insidetextanchor='start', textangle=0, constraintext='none', textfont=dict(color='white', size=15), hovertemplate='%{y}: %{x:.1f} orders per store per night<extra></extra>'))
    # Both labels end at their line, one above the other, so neither runs off a phone screen
    for x, t, up in ((line_fee, f'{line_fee:.0f} needed if everyone pays ₹25', 0), (line_now, f'{line_now:.0f} needed today', 18)):
        f.add_vline(x=x, line=dict(color=INK, width=1.5, dash='dot')); note(f, x, 1.0, t, yref='paper', yanchor='bottom', xanchor='right', xshift=-4, yshift=up)
    base(f, 288, t=48); f.update_yaxes(autorange='reversed', tickfont=dict(color=INK, size=15), showgrid=False); f.update_xaxes(range=[0, 64], title='Orders per store per night')
    return f

def weekly(d, col, fmt, prefix='', suffix=''):
    f = go.Figure()
    for s, c in (('Day', DAY), ('Night', NIGHT)):
        x = d[d.series == s]
        if len(x):
            f.add_trace(go.Scatter(x=x.k, y=x[col], name=s, mode='lines+markers', line=dict(color=c, width=2.5), marker=dict(size=7), hovertemplate=f'{s}: {prefix}%{{y:{fmt}}}{suffix}<extra></extra>')); note(f, x.k.iloc[-1], x[col].iloc[-1], s, xanchor='left', xshift=10, font=dict(color=INK, size=15))
    base(f, 270, r=56); f.update_layout(hovermode='x unified'); f.update_xaxes(title='Week (nights launched in week 9)', dtick=1, range=[d.k.min()-.4, d.k.max()+.4]); f.update_yaxes(tickprefix=prefix, ticksuffix=suffix, rangemode='tozero')
    return f

def bridge(now, fee, stop, plan):
    """From today's 8-week result to the plan's, in rupees."""
    x = ['Today', '₹25 fee for<br>everyone', 'Keep 6 of<br>16 stores', 'The plan']; v = [now, fee, stop, plan]; L = [i/1e5 for i in v]
    f = go.Figure(go.Bar(x=x, y=[L[0], L[1], L[2], L[3]], base=[0, L[0], L[0]+L[1], 0], marker_color=[BAD, NIGHT, NIGHT, GOOD if plan >= 0 else BAD], customdata=[lakh(i) for i in v], hovertemplate='%{customdata}<extra></extra>'))
    for i, (a, b) in enumerate(zip([L[0], L[0]+L[1], L[3], L[3]], v)): note(f, i, a, f'<b>{b/1e5:+.2f}</b>'.replace('-', '−'), yshift=-14 if i == 0 else 14, font=dict(color=INK, size=16))
    for i, y in ((0, L[0]), (1, L[0]+L[1]), (2, L[3])): f.add_shape(type='line', x0=i+.29, x1=i+.71, y0=y, y1=y, line=dict(color='#A9ACBF', width=1.2))
    base(f, 330); f.update_yaxes(range=[-7.9, 3.9], title='₹ lakh, 8 weeks', zeroline=True); f.update_xaxes(tickfont=dict(color=INK, size=14), tickangle=0)
    return f

def moves(lines, band, at, marks):
    """8-week result against the share of a closed store's orders that moves. lines: {label: (at 0%, at 100%)} in rupees, the kept stores first. band: their 95% range at each 10%. at: the slider. marks: (share, rupees, text)."""
    f = go.Figure(); x = list(range(0, 101, 10)); lo, hi = ([v/1e5 for v in b] for b in band)
    f.add_trace(go.Scatter(x=x+x[::-1], y=hi+lo[::-1], fill='toself', fillcolor='rgba(61,55,201,.13)', mode='lines', line=dict(width=0), hoverinfo='skip'))
    for (n, (a, b)), (c, w, d) in zip(lines.items(), ((NIGHT, 4, 'solid'), (INK, 2, 'dash'), (CONTROL, 2, 'solid'))):
        y = [(a+(b-a)*i/100)/1e5 for i in x]; f.add_trace(go.Scatter(x=x, y=y, mode='lines', line=dict(color=c, width=w, dash=d), customdata=[lakh(v*1e5) for v in y], hovertemplate=n+', %{x}% move: %{customdata}<extra></extra>')); note(f, 100, y[-1], f'<b>{n}</b>', xanchor='left', xshift=6, font=dict(color=c, size=14))
        if n == list(lines)[0]: v = a+(b-a)*at/100; f.add_trace(go.Scatter(x=[at], y=[v/1e5], mode='markers', marker=dict(size=13, color=c, symbol='diamond', line=dict(color='white', width=2)), hoverinfo='skip'))
    f.add_vline(x=at, line=dict(color=INK, width=1.2, dash='dot')); f.add_hline(y=0, line=dict(color='#A9ACBF', width=1.2))
    for s, y, t in marks: f.add_trace(go.Scatter(x=[s], y=[y/1e5], mode='markers', marker=dict(size=9, color='white', line=dict(color=INK, width=2)), hoverinfo='skip')); note(f, s, y/1e5, t, showarrow=True, arrowhead=0, arrowwidth=1.2, arrowcolor=INK, standoff=6, ax=0, ay=-2 if s < 50 else -.9, ayref='y', xanchor='left' if s < 50 else 'right', align='left' if s < 50 else 'right')
    base(f, 370, r=72); f.update_xaxes(title='Orders that move when a store closes', ticksuffix='%', range=[-1, 101], tickvals=[0, 20, 40, 60, 80, 100]); f.update_yaxes(title='8-week result, ₹ lakh', range=[-2.7, 4.6], zeroline=False)
    return f

def stress(rows):
    """rows: (name, today, plan) in rupees. The gap between the dots is what the plan is worth."""
    f = go.Figure()
    for i, (n, a, b) in enumerate(rows):
        f.add_shape(type='line', x0=a/1e5, x1=b/1e5, y0=i, y1=i, line=dict(color='#B4B7C9', width=3)); note(f, 1.02, i, f'<b>₹{(b-a)/1e5:.1f} lakh</b>', xref='paper', xanchor='left', font=dict(color=INK, size=15))
    for j, (c, t) in enumerate(((BAD, 'Today'), (NIGHT, 'The plan'))): f.add_trace(go.Scatter(x=[r[1+j]/1e5 for r in rows], y=list(range(len(rows))), mode='markers', marker=dict(size=13, color=c, symbol=['circle', 'diamond'][j]), customdata=[lakh(r[1+j]) for r in rows], hovertemplate=t+': %{customdata}<extra></extra>'))
    note(f, 1.02, -.95, 'Better by', xref='paper', xanchor='left', font=dict(color=MUTED, size=14))
    f.add_vline(x=0, line=dict(color='#A9ACBF', width=1.2)); base(f, 60+42*len(rows), r=92); f.update_yaxes(zeroline=False, tickvals=list(range(len(rows))), ticktext=[r[0] for r in rows], range=[len(rows)-.5, -1.4], showgrid=False, tickfont=dict(color=INK, size=14), automargin=True); f.update_xaxes(title='8-week night result, ₹ lakh', range=[-18, 6.5], tickvals=[-10, 0], tickangle=0)
    return f

def pnl(rows):
    x = [r['city'] for r in rows]; y = [r['pnl']/1e5 for r in rows]; e = [1.96*r['se']/1e5 for r in rows]; lab = [lakh(r['pnl']) if r['stores'] else 'Closed' for r in rows]
    f = go.Figure(go.Bar(x=x, y=y, marker_color=[GOOD if v >= 0 else BAD for v in y], error_y=dict(type='data', array=e, color=INK, thickness=1.2, width=5), customdata=lab, hovertemplate='%{x}: %{customdata}<extra></extra>'))
    for a, v, s, t in zip(x, y, e, lab): note(f, a, v+s if v >= 0 else v-s, t, yshift=13 if v >= 0 else -13, font=dict(color=INK, size=14))   # label sits past the error bar
    base(f, 300); f.update_yaxes(title='8-week result, ₹ lakh', tickformat='.1f', zeroline=True, range=[min(-1.0, min(v-s for v, s in zip(y, e))*1.25), max(1.6, max(v+s for v, s in zip(y, e))*1.25)]); f.update_xaxes(tickfont=dict(color=INK, size=14))
    return f

def heat(d):
    """Margin per order: hour bands down, cities across. The value is printed in every cell, so the colour only repeats it."""
    f = go.Figure(go.Heatmap(z=d.values, x=list(d.columns), y=[b.replace(' ', '<br>') for b in d.index], zmin=-100, zmid=0, zmax=100, colorscale=[[0, '#E58A97'], [.5, '#FFFFFF'], [1, '#A9D8B8']], showscale=False, xgap=3, ygap=3,
                             text=[[inr(v, 2) if v == v else 'No orders' for v in r] for r in d.values], texttemplate='%{text}', textfont=dict(color=INK, size=14), hovertemplate='%{x}, %{y}: %{text}<extra></extra>'))
    base(f, 78+50*len(d)); f.update_xaxes(side='top', tickfont=dict(color=INK, size=13), tickangle=0); f.update_yaxes(autorange='reversed', showgrid=False, tickfont=dict(color=INK, size=13))
    return f

def fade(lift, lo, hi, need):
    wk = list(range(1, len(lift)+1)); f = go.Figure()
    f.add_trace(go.Scatter(x=wk+wk[::-1], y=hi+lo[::-1], fill='toself', fillcolor='rgba(208,58,122,.16)', mode='lines', line=dict(width=0), hoverinfo='skip')); f.add_trace(go.Scatter(x=wk, y=lift, mode='lines+markers', line=dict(color=FREE, width=3), marker=dict(size=8), customdata=list(zip(lo, hi)), hovertemplate='Week %{x}: %{y:+.1f}% (95% range %{customdata[0]:.1f} to %{customdata[1]:.1f})<extra></extra>'))
    f.add_hline(y=need, line=dict(color=INK, width=1.5, dash='dot')); note(f, 8, need, f'{need:.0f}% needed to pay for itself', yanchor='bottom', xanchor='right', font=dict(color=INK, size=15))
    for i in (0, len(lift)-1): note(f, wk[i], lift[i], f'<b>{lift[i]:+.1f}%</b>' if lift[i] else '<b>0.0%</b>', yshift=16, xshift=22 if i == 0 else 0, font=dict(color=INK, size=15))
    base(f, 350); f.update_xaxes(title='Weeks since launch', dtick=1, range=[.7, 8.4]); f.update_yaxes(ticksuffix='%', range=[-12, 76], title='Extra night orders', zeroline=True)
    return f

def forest(rows):
    """rows: (name, effect %, low, high, plain-word verdict). Each verdict sits under its name, clear of the zero line."""
    f = go.Figure(); names = []
    for i, (n, e, lo, hi, t) in enumerate(rows):
        c = CONTROL if lo < 0 < hi else GOOD if e > 0 else BAD; f.add_shape(type='line', x0=lo, x1=hi, y0=i, y1=i, line=dict(color=c, width=4)); f.add_trace(go.Scatter(x=[e], y=[i], mode='markers', marker=dict(size=13, color=c), hovertemplate=f'{n}: {e:+.1f}% ({lo:+.1f} to {hi:+.1f})<extra></extra>'))
        names.append(f"{n}<br><span style='color:{c}'><b>{e:+.1f}%</b></span> <span style='color:{MUTED}'>{t}</span>".replace('-', '−'))
    f.add_vline(x=0, line=dict(color='#A9ACBF', width=1.2)); base(f, 60+62*len(rows)); f.update_yaxes(zeroline=False, tickvals=list(range(len(rows))), ticktext=names, range=[len(rows)-.5, -.5], showgrid=False, tickfont=dict(color=INK, size=14), automargin=True); f.update_xaxes(ticksuffix='%', title='Compared with control', range=[-46, 46])
    return f

def forecast(actual, lines):
    """actual: weekly night orders, weeks 9-16. lines: {name: (values, low, high)} for weeks 17-20."""
    f = go.Figure(go.Scatter(x=list(range(9, 17)), y=actual, mode='lines+markers', line=dict(color=NIGHT, width=2.5), marker=dict(size=7), hovertemplate='Week %{x}: %{y:,.0f}<extra></extra>')); wk = list(range(17, 21))
    for (n, (v, lo, hi)), c in zip(lines.items(), (NIGHT, CONTROL, GOOD)):
        f.add_trace(go.Scatter(x=wk+wk[::-1], y=hi+lo[::-1], fill='toself', fillcolor=c, opacity=.14, mode='lines', line=dict(width=0), hoverinfo='skip')); f.add_trace(go.Scatter(x=wk, y=v, mode='lines', line=dict(color=c, width=2.5, dash='dot'), hovertemplate=n+', week %{x}: %{y:,.0f}<extra></extra>'))
    a, b, c = list(lines); note(f, 20, lines[a][0][-1], a, xanchor='left', xshift=8, yshift=9); note(f, 20, lines[b][0][-1], b, xanchor='left', xshift=8, yshift=-9); note(f, 20, lines[c][0][-1], c, xanchor='left', xshift=8)
    base(f, 300, r=132); f.update_xaxes(title='Week', tickvals=[9, 12, 16, 20], range=[8.6, 20.3]); f.update_yaxes(title='Night orders a week', rangemode='tozero', tickformat=',')
    return f

def funnel(steps):
    v = [s['rows'] for s in steps]; f = go.Figure(go.Bar(y=[s['step'] for s in steps], x=v, orientation='h', marker_color=[CONTROL]*(len(v)-1)+[NIGHT], text=[f'{x:,}' + (f'   (−{v[i-1]-x:,})' if i else '') for i, x in enumerate(v)], textposition='inside', insidetextanchor='start', textfont=dict(color='white', size=15), hoverinfo='skip'))
    base(f, 250); f.update_yaxes(autorange='reversed', showgrid=False, tickfont=dict(color=INK, size=14), automargin=True); f.update_xaxes(visible=False)
    return f
