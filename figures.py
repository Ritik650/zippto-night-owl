"""Plotly figures shared by the dashboard and the PDF report, so both always show the same picture."""
import plotly.graph_objects as go
INK, MUTED, GRID = '#191919', '#666666', '#e9ecf0'
NIGHT, DAY, FREE, CONTROL = '#257de0', '#9aa3af', '#6a4ce2', '#9aa3af'   # colour follows the thing, never its rank
GOOD, BAD = '#0a8a1c', '#dc3c3d'                                          # only for gain / loss

def inr(v, d=0): return ('−' if v < 0 else '') + '₹' + f'{abs(v):,.{d}f}'
def lakh(v): return ('−' if v < 0 else '+') + '₹' + f'{abs(v)/1e5:.2f} lakh'

def base(fig, h=320, **k):
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter, sans-serif', size=13, color=INK),
                      showlegend=False, hoverlabel=dict(bgcolor='white', font_size=13), bargap=.45, **k)
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont_color=MUTED, title_font_color=MUTED); fig.update_yaxes(gridcolor=GRID, zerolinecolor='#c9ced6', tickfont_color=MUTED, title_font_color=MUTED)
    return fig

def breakeven(cities, per_night, line_now, line_fee):
    f = go.Figure(go.Bar(y=cities, x=per_night, orientation='h', marker=dict(color=NIGHT, cornerradius=4), text=[f'{v:.0f}' for v in per_night], textposition='inside', insidetextanchor='start', textfont=dict(color='white', size=14),
                         hovertemplate='%{y}: %{x:.1f} orders per store per night<extra></extra>'))
    for x, t, pos in ((line_fee, f'{line_fee:.0f} needed with the ₹25 fee', 'top left'), (line_now, f'{line_now:.0f} needed today', 'top right')):
        f.add_vline(x=x, line=dict(color=INK, width=1.5, dash='dot'), annotation=dict(text=t, font=dict(size=12, color=INK), yshift=16), annotation_position=pos)
    base(f, 290); f.update_layout(margin=dict(t=34)); f.update_yaxes(autorange='reversed', tickfont_color=INK); f.update_xaxes(range=[0, 66], title='Orders per store per night')
    return f

def waterfall(k):
    """k: goods_margin, fee, rider, packaging, store, all per order"""
    steps = [('Goods (22%)', k['goods_margin']), ('Fee', k['fee']), ('Rider', -k['rider']), ('Packing', -k['packaging']), ('Store', -k['store'])]; tot = sum(v for _, v in steps); run, bases = 0, []
    for _, v in steps: bases.append(run if v >= 0 else run+v); run += v
    x = [s for s, _ in steps]+['Margin']; v = [a for _, a in steps]+[tot]; b = bases+[0]
    f = go.Figure(go.Bar(x=x, y=[abs(a) if i < 5 else a for i, a in enumerate(v)], base=b, marker=dict(color=[NIGHT if a >= 0 else DAY for a in v[:-1]]+[GOOD if tot >= 0 else BAD], cornerradius=4),
                         text=[inr(a, 2) for a in v], textposition='outside', cliponaxis=False, textfont_size=12, constraintext='none', hovertemplate='%{x}: %{text}<extra></extra>'))
    base(f, 290); f.update_layout(margin=dict(t=26)); f.update_yaxes(tickprefix='₹', range=[min(0, tot)*1.7, 165]); f.update_xaxes(tickfont_color=INK, tickangle=0)
    return f

def weekly(d, col, fmt, prefix='', suffix=''):
    """d: long frame with k (week), series, value columns"""
    f = go.Figure()
    for s, c in (('Day', DAY), ('Night', NIGHT)):
        x = d[d.series == s]
        if len(x):
            f.add_trace(go.Scatter(x=x.k, y=x[col], name=s, mode='lines+markers', line=dict(color=c, width=2.5), marker=dict(size=7), hovertemplate=f'{s}, week %{{x}}: {prefix}%{{y:{fmt}}}{suffix}<extra></extra>'))
            f.add_annotation(x=x.k.iloc[-1], y=x[col].iloc[-1], text=s, showarrow=False, xanchor='left', xshift=10, font=dict(color=INK, size=13))
    base(f, 280); f.update_layout(margin=dict(r=52), hovermode='x unified'); f.update_xaxes(title='Week', dtick=1); f.update_yaxes(tickprefix=prefix, ticksuffix=suffix, rangemode='tozero')
    return f

def pnl(rows):
    x = [r['city'] for r in rows]; y = [r['pnl']/1e5 for r in rows]; e = [1.96*r['se']/1e5 for r in rows]; lab = [lakh(r['pnl']) if r['stores'] else 'Closed' for r in rows]
    f = go.Figure(go.Bar(x=x, y=y, marker=dict(color=[GOOD if v >= 0 else BAD for v in y], cornerradius=4), error_y=dict(type='data', array=e, color=INK, thickness=1.2, width=5), customdata=lab, hovertemplate='%{x}: %{customdata}<extra></extra>'))
    for a, v, s, t in zip(x, y, e, lab): f.add_annotation(x=a, y=v+s if v >= 0 else v-s, text=t, showarrow=False, yshift=13 if v >= 0 else -13, font=dict(color=INK, size=13))   # label sits past the error bar
    base(f, 320); f.update_yaxes(title='8-week result, ₹ lakh', tickformat='.1f', range=[min(-1.0, min(v-s for v, s in zip(y, e))*1.25), max(1.6, max(v+s for v, s in zip(y, e))*1.25)]); f.update_xaxes(tickfont_color=INK)
    return f
