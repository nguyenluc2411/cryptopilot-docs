"""Report 7 Figure 1, the features mindmap: python mindmap.py CryptoPilot_Mindmap_Features.drawio"""
import sys
from xml.sax.saxutils import escape
OUT=sys.argv[1]
LEFT=[
 ("Guest<br>Access",["Public market overview","Search trading pairs","Basic coin detail &amp; chart","Public forum posts &amp; news","Register to unlock Trader features"]),
 ("Account &amp;<br>Subscription",["Register / Login / Logout","Email verification &amp; password reset","Profile management","Trading preferences (capital, risk %)","Package purchase (SePay / MoMo)","Package status &amp; renewal"]),
 ("Market<br>Analysis",["Realtime prices &amp; top gainers/losers","Search trading pairs","Coin detail &amp; candlestick chart","Indicators (MA/EMA, RSI, MACD, Volume)","Support/Resistance &amp; setup score","Futures metrics (funding, OI, Long/Short)","Chart drawings &amp; layouts"]),
 ("Trading Plan<br>&amp; Risk",["Spot / Futures trading plan","Risk/Reward &amp; position size","Max loss &amp; liquidation estimate","Risk warnings (no SL, low R:R, risk %)","Futures calculator"]),
 ("Paper Trading<br>&amp; Journal",["Demo wallet (Spot / Futures)","Simulated orders &amp; positions","Trading journal &amp; strategy notes","Performance dashboard (win rate, PnL)","Demo wallet reset"]),
]
RIGHT=[
 ("Watchlist<br>&amp; Alerts",["Watchlist","Price / indicator alerts","Background alert scan","In-app / push notifications"]),
 ("AI Trading<br>Assistant",["Explain technical analysis","Explain setup score &amp; risk warnings","Journal review (repeated mistakes)","Disclaimer &amp; no buy/sell guard"]),
 ("Community<br>&amp; News",["Forum posts tagged by coin/market","Comment, like, save, report","Video posts (active package)","Member profiles","Aggregated crypto news"]),
 ("Mobile App<br>(Flutter)",["Market overview","Watchlist &amp; alerts","Trading journal","AI chat","Push notifications"]),
 ("System<br>Administration",[("Master data",["Trading pairs &amp; markets","Packages","News sources &amp; crawl schedule","AI prompts &amp; disclaimer","Announcements"]),"User accounts &amp; status","Forum moderation","Subscriptions &amp; payments","Reports &amp; dashboard","System &amp; audit logs","Market maintenance"]),
]
ROW=40; GAP=40; LH=30; CY=560
cells=[]; nid=[1]
def new():
    nid[0]+=1; return f"n{nid[0]}"
def vertex(val,x,y,w,h,style):
    i=new(); cells.append(f'<mxCell id="{i}" value="{escape(val,{chr(34):"&quot;"})}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'); return i
def edge(s,t,style,pts=None):
    i=new(); arr="" if not pts else '<Array as="points">'+"".join(f'<mxPoint x="{x}" y="{y}"/>' for x,y in pts)+'</Array>'
    cells.append(f'<mxCell id="{i}" style="{style}" edge="1" parent="1" source="{s}" target="{t}"><mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')
CENTER="rounded=1;whiteSpace=wrap;html=1;fillColor=#3B87DB;strokeColor=#2B6CB0;fontColor=#FFFFFF;fontStyle=1;fontSize=26;arcSize=8;fontFamily=Helvetica;"
BR="rounded=1;whiteSpace=wrap;html=1;fillColor=#E6E6E6;strokeColor=none;fontColor=#333333;fontStyle=1;fontSize=17;arcSize=12;fontFamily=Helvetica;"
LEAF="shape=partialRectangle;whiteSpace=wrap;html=1;top=0;left=0;right=0;bottom=1;fillColor=none;strokeColor=#B3B3B3;fontSize=16;verticalAlign=bottom;spacingBottom=0;fontFamily=Helvetica;fontColor=#000000;"
def E(side,lvl,k=0):
    col="#808080" if lvl==0 else "#B3B3B3"
    if lvl:
        pts=("exitX=0;exitY=0.5;entryX=1;entryY=1;" if side=="L" else "exitX=1;exitY=0.5;entryX=0;entryY=1;")
        return "edgeStyle=elbowEdgeStyle;elbow=horizontal;rounded=1;html=1;endArrow=none;strokeColor=%s;strokeWidth=1.5;entryPerimeter=0;exitDx=0;exitDy=0;entryDx=0;entryDy=0;"%col+pts
    cx=0.3 if side=="L" else 0.7
    sx=0 if side=="L" else 1
    ex={0:"exitX=%s;exitY=0;"%cx,1:"exitX=%s;exitY=0.25;"%sx,2:"exitX=%s;exitY=0.5;"%sx,3:"exitX=%s;exitY=0.75;"%sx,4:"exitX=%s;exitY=1;"%cx}[k]
    en="entryX=1;entryY=0.5;" if side=="L" else "entryX=0;entryY=0.5;"
    return "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=none;strokeColor=%s;strokeWidth=1.5;exitDx=0;exitDy=0;entryDx=0;entryDy=0;"%col+ex+en
def rows(leaves): return sum(len(l[1]) if isinstance(l,tuple) else 1 for l in leaves)
def side(branches,s,cx,cy0,center):
    total=sum(max(rows(b[1])*ROW,80) for b in branches)+GAP*(len(branches)-1)
    y=cy0-total/2; out=[]
    for k,(name,leaves) in enumerate(branches):
        h=max(rows(leaves)*ROW,80)
        bx= 380 if s=="L" else 1060
        b=vertex(name,bx,y+h/2-40,170,80,BR)
        ey=(k+1)/(len(branches)+1)
        pts=None
        if s=="R" and k in (1,2):
            X={1:990,2:1025}[k]; ey=CY-65+130*(0.25 if k==1 else 0.5); by=y+h/2
            pts=[(X,ey),(X,by)]
        edge(center,b,E(s,0,k),pts)
        ry=y
        for l in leaves:
            if isinstance(l,tuple):
                n=len(l[1]); my=ry+n*ROW/2-LH
                m=vertex(l[0],1290,my,150,LH,LEAF); edge(b,m,E(s,1))
                for j,sl in enumerate(l[1]):
                    t=vertex(sl,1490,ry+j*ROW+ROW-LH,290,LH,LEAF); edge(m,t,E(s,1))
                ry+=n*ROW
            else:
                x= 20 if s=="L" else 1290
                w= 320 if s=="L" else 340
                t=vertex(l,x,ry+ROW-LH,w,LH,LEAF); edge(b,t,E(s,1)); ry+=ROW
        y+=h+GAP
c=vertex("CRYPTOPILOT<br>SYSTEM",720,CY-65,240,130,CENTER)
side(LEFT,"L",0,CY,c); side(RIGHT,"R",0,CY,c)
xml=('<mxfile host="app.diagrams.net"><diagram id="mindmap" name="Mindmap Features"><mxGraphModel dx="1600" dy="1200" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="1900" pageHeight="1200" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
     +"".join(cells)+'</root></mxGraphModel></diagram></mxfile>')
open(OUT,'w',encoding='utf-8').write(xml); print("ok",len(cells))
