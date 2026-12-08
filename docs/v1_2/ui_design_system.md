# V1.2 UI Design System

**Product:** Multi-Store Restaurant Business Analytics  
**Tone:** Modern B-end SaaS analytics (Airtable / clean enterprise dashboards inspired, not copied)

## Brand colors

| Token | Hex | Usage |
|-------|-----|-------|
| `primary` | `#0F766E` | Primary actions, key series |
| `secondary` | `#2563EB` | Secondary series / links |
| `accent` | `#D97706` | Highlights, warnings soft |
| `danger` | `#DC2626` | Errors, revoke |
| `success` | `#059669` | Success / ok status |
| `bg` | `#F5F7FA` | App background |
| `surface` | `#FFFFFF` | Cards / sidebar |
| `border` | `#E5E7EB` | Dividers |
| `text` | `#0F172A` | Titles |
| `text_muted` | `#64748B` | Captions |

## Typography

- Font: DM Sans + Noto Sans SC
- Page title: 24–28px / 700
- Section: 16–18px / 600
- Body: 14px / 400
- Caption: 12–13px / muted

## Layout

- Max content width ≈ 1180px
- Page padding: top 1.2rem, bottom 2.5rem
- Card radius: 14px
- Card shadow: `0 1px 2px rgba(16,24,40,.04)`
- Gap between sections: 12–16px

## Components

1. **KPI card** — value + label + short help caption  
2. **Page header** — title + subtitle + mode banner  
3. **Filter bar** — stores + date range + meta strip  
4. **Empty state** — clear message, no fake zeros when “no data”  
5. **Status tag** — error / warning / info / success  
6. **Export button** — consistent CSV export  
7. **Plotly charts** — shared layout + colorway `[primary, secondary, accent, #7C3AED, #0891B2]`  

## Tables

- Chinese headers via column map  
- Prefer `st.dataframe` with search box above  
- Avoid exposing internal English field names to operators  

## Do / Don’t

- Do: light background, calm teal primary  
- Don’t: neon gradients, purple-glow AI clichés, fake “净利润” KPI  
