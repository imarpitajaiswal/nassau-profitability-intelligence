from pathlib import Path
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
BASE=Path(__file__).parent
st.set_page_config(page_title='NASSAU | Profitability Intelligence',layout='wide')
@st.cache_data
def load():
 return pd.read_csv(BASE/'cleaned.csv',parse_dates=['Order Date','Ship Date'])
def summarize(d,key):
 a=d.groupby(key,as_index=False).agg(Revenue=('Sales','sum'),Profit=('Gross Profit','sum'),Cost=('Cost','sum'),Units=('Units','sum'))
 a['Margin %']=100*a.Profit/a.Revenue
 a['Profit per unit']=a.Profit/a.Units
 a['Profit share %']=100*a.Profit/a.Profit.sum() if a.Profit.sum()!=0 else np.nan
 a['Revenue share %']=100*a.Revenue/a.Revenue.sum()
 return a.sort_values('Profit',ascending=False)
d=load(); st.title('NASSAU | Profitability Intelligence'); st.caption('Product performance · Margin risk · Portfolio intelligence | Currency units (CU); currency unverified')
with st.sidebar:
 st.header('Global filters')
 dates=st.date_input('Order date range',(d['Order Date'].min().date(),d['Order Date'].max().date()))
 divisions=st.multiselect('Division',sorted(d.Division.unique()),default=sorted(d.Division.unique()))
 search=st.text_input('Product search')
 threshold=st.slider('Margin risk threshold (%)',0,100,50)
 page=st.radio('Analysis',['Executive Overview','Product Intelligence','Division Performance','Cost & Margin Diagnostics','Pareto Analysis','Factory Intelligence','What-if Simulator','Methodology & Data Quality'])
if len(dates)!=2: st.info('Select both dates.'); st.stop()
f=d[d['Order Date'].dt.date.between(*dates)&d.Division.isin(divisions)&d['Product Name'].str.contains(search,case=False,regex=False)]
if f.empty: st.warning('No records match your filters.'); st.stop()
p=summarize(f,'Product Name'); v=summarize(f,'Division'); fac=summarize(f,'Factory'); m=summarize(f,'Month').sort_values('Month'); revenue=f.Sales.sum(); profit=f['Gross Profit'].sum(); cost=f.Cost.sum(); units=f.Units.sum()
def chart(fig): st.plotly_chart(fig,use_container_width=True)
def table(a): st.dataframe(a,hide_index=True,use_container_width=True)
st.header(page)
if page=='Executive Overview':
 for col,(label,val) in zip(st.columns(5),[('Revenue',f'CU {revenue:,.2f}'),('Gross profit',f'CU {profit:,.2f}'),('Gross margin',f'{100*profit/revenue:.2f}%'),('Units',f'{units:,}'),('Profit / unit',f'CU {profit/units:.2f}')]): col.metric(label,val)
 chart(px.line(m,x='Month',y=['Revenue','Profit'],markers=True)); chart(px.line(m,x='Month',y='Margin %',markers=True))
 st.info(f"{p.iloc[0]['Product Name']} leads profit contribution ({p.iloc[0]['Profit share %']:.2f}%). Monthly portfolio margin volatility: {m['Margin %'].std(ddof=0):.2f} percentage points across {len(m)} observed months.")
 chart(px.bar(v,x='Division',y=['Revenue','Profit'],barmode='group'))
elif page=='Product Intelligence':
 chart(px.bar(p,x='Profit',y='Product Name',orientation='h',color='Margin %')); chart(px.bar(p.sort_values('Margin %'),x='Margin %',y='Product Name',orientation='h'))
 r=p.Revenue.median(); g=100*profit/revenue
 p['Portfolio segment']=np.select([(p.Revenue>=r)&(p['Margin %']>=g),(p.Revenue>=r)&(p['Margin %']<g),(p.Revenue<r)&(p['Margin %']>=g)],['High revenue / high margin','High revenue / low margin','Low revenue / high margin'],default='Low revenue / low margin')
 fig=px.scatter(p,x='Revenue',y='Margin %',size='Units',color='Portfolio segment',hover_name='Product Name'); fig.add_vline(x=r); fig.add_hline(y=g); chart(fig); table(p)
 st.caption('High revenue means at least the selected product median; high margin means at least the selected portfolio weighted margin. Low-volume high-margin products warrant demand testing, not automatic expansion.')
elif page=='Division Performance':
 chart(px.bar(v,x='Division',y=['Revenue','Profit'],barmode='group')); chart(px.bar(v,x='Division',y='Margin %')); chart(px.box(f,x='Division',y='Gross Margin %',points=False)); table(v)
 st.info(f"{v.iloc[0].Division} accounts for {v.iloc[0]['Profit share %']:.2f}% of selected profit. Box plots show transaction-level margin distributions; division KPIs are revenue-weighted.")
elif page=='Cost & Margin Diagnostics':
 p['Risk']=np.where(p['Margin %']<threshold,'Below threshold','At or above threshold'); chart(px.scatter(p,x='Cost',y='Revenue',color='Risk',size='Units',hover_name='Product Name')); table(p[p.Risk=='Below threshold']); st.info(f"{(p.Risk=='Below threshold').sum()} products fall below the selected threshold. Review pricing, sourcing and demand before discontinuation; gross margin excludes overhead.")
elif page=='Pareto Analysis':
 for metric in ['Revenue','Profit']:
  a=p.sort_values(metric,ascending=False).copy(); a['Cumulative %']=100*a[metric].cumsum()/a[metric].sum(); n=int((a['Cumulative %']<80).sum()+1); n=min(n,len(a)); fig=go.Figure(go.Bar(x=a['Product Name'],y=a[metric],name=metric)); fig.add_scatter(x=a['Product Name'],y=a['Cumulative %'],yaxis='y2',name='Cumulative %'); fig.update_layout(yaxis2=dict(overlaying='y',side='right',range=[0,105]),xaxis_tickangle=-45); fig.add_shape(type='line',x0=0,x1=1,xref='paper',y0=80,y1=80,yref='y2',line=dict(dash='dash')); chart(fig); st.write(f'{n} of {len(a)} products ({100*n/len(a):.1f}%) reach at least 80% of {metric.lower()}.')
elif page=='Factory Intelligence':
 coords={"Lot's O' Nuts":(32.881893,-111.768036),"Wicked Choccy's":(32.076176,-81.088371),'Sugar Shack':(48.11914,-96.18115),'Secret Factory':(41.446333,-90.565487),'The Other Factory':(35.1175,-89.971107)}
 fac['lat']=fac.Factory.map(lambda x:coords[x][0]); fac['lon']=fac.Factory.map(lambda x:coords[x][1]); chart(px.scatter_geo(fac,lat='lat',lon='lon',size='Revenue',color='Margin %',hover_name='Factory',scope='usa')); chart(px.bar(fac,x='Factory',y=['Revenue','Profit'],barmode='group')); table(fac); st.caption('Factory attribution follows supplied product mapping; this is not a measure of plant operating efficiency or capacity.')
elif page=='What-if Simulator':
 change=st.slider('Selling price change (%)',-20,30,5); reduction=st.slider('Manufacturing cost reduction (%)',0,30,5); nr=revenue*(1+change/100); nc=cost*(1-reduction/100); npf=nr-nc
 st.metric('Scenario gross profit',f'CU {npf:,.2f}',f'CU {npf-profit:,.2f}'); st.metric('Scenario gross margin',f'{100*npf/nr:.2f}%',f'{100*npf/nr-100*profit/revenue:.2f} pp'); st.warning('Scenario only: units and product mix held constant; no demand elasticity, overhead or tax modeled.')
else:
 st.json(__import__('json').loads((BASE/'audit.json').read_text())); st.markdown('**Definitions:** Weighted gross margin = sum(gross profit) / sum(sales). Profit per unit = sum(gross profit) / sum(units). Contribution uses the selected portfolio denominator. Margin volatility is population standard deviation of observed monthly weighted margins. Ship dates are anomalous and excluded from time analysis. Currency is unverified; monetary values are expressed in CU. Source: supplied CSV and factory mapping. No causal or predictive claims.')
st.download_button('Download product summary',p.to_csv(index=False),'product_summary.csv','text/csv')
