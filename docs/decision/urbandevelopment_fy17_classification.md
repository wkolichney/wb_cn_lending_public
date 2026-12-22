## 1. (historic)urban development doesn't map to anything in fy 17
## 2. how to solve
  - do i need it? 
    - do projects with that major sector fit our scope? 
      - **answer**: 64
  - what are the projects associated? anything that could be gleaned about designation based on the name of the project
  - **answer**: didn't bother to look into project names, just used sub sector, see unique subsector below
  
```python
[
    '(Historic)Other urban development',
    '(Historic)Urban management',
    '(Historic)Urban development adjustment',
    '(Historic)Urban housing',
    '(Historic)Urban environment'
]
```

## 3. Reorganzing urban development's sub sectors into other major sectors

```python
URBAN_DEVELOPMENT_SUBSECTOR_REMAP = {
    'YX': ['(Historic)Urban housing'],
    'BX': ['(Historic)Urban management', '(Historic)Other urban development', '(Historic)Urban development adjustment'],
    'WX': ['(Historic)Urban environment']
}
```
### Urban housing to YX: Industry, services and trade justification

[Sector Taxonomy and definitions (Revised July 1, 2016)](https://thedocs.worldbank.org/en/doc/538321490128452070-0290022017/original/NewSectorTaxonomyanddefinitions.pdf) 

p.i

Under YX, there's YH: Housing Construction. Pretty simple leap in logic here.

Supporting: [Sector and Theme Operational Coding Remap (22-Feb-17)](https://thedocs.worldbank.org/en/doc/851671563291303937-0290022018/render/SectorandThemeremapv2crosswalk.pdf)

- p.1 disclaimer: same as the BX section; mapping by documented "rules of thumb."



### Urban management, Other urban development, Urban development adjustment to BX: Public Administration



[Sector Taxonomy and definitions (Revised July 1, 2016)](https://thedocs.worldbank.org/en/doc/538321490128452070-0290022017/original/NewSectorTaxonomyanddefinitions.pdf) 

p.ii, p.29–30

Under BX, there's BH: Sub-National Government (p.ii table of contents, definition p.29–30). BH's definition explicitly covers cities: "states or provinces, counties, cities, and towns, as well as public utility companies ... and other special-purpose subnational government entities." Its coded activities are governance and finance of lower-tier governments: intergovernmental fiscal reform, subnational public financial management, governance arrangements for service delivery, subnational public investment management.

- Urban management: managing a city's administration and finances is what BH describes. Direct fit.
- Urban development adjustment: adjustment (policy-based) lending supports policy and institutional reform, not construction. At the city level, that matches BH's "intergovernmental fiscal system reforms" and "decision-making autonomy" examples.
- Other urban development: residual category. Defaults to the BX/BH home of the group since no FY17 sector is named "urban."

Supporting: [Sector and Theme Operational Coding Remap (22-Feb-17)](https://thedocs.worldbank.org/en/doc/851671563291303937-0290022018/render/SectorandThemeremapv2crosswalk.pdf)

p.13, p.17

- p.13: in the FY17 *theme* taxonomy, 437 Municipal Institution Building sits under 43 Public Administration (within 40 Public Sector Management). The Bank itself files city-government capacity building under public administration.
- p.17: the 2003–2016 urban themes included 72 Municipal finance and 73 Municipal governance and institution building, so the non-physical side of urban lending was framed as governance before FY17 as well.
- p.1 disclaimer: the Bank says a fully accurate mapping of old to new categories is "impossible" and that it applied "rules of thumb," so this is a documented judgment call, not an official crosswalk.

### Urban environment to WX: Water, Sanitation and Waste Management justification

[Sector Taxonomy and definitions (Revised July 1, 2016)](https://thedocs.worldbank.org/en/doc/538321490128452070-0290022017/original/NewSectorTaxonomyanddefinitions.pdf) 

p.ii, p.34–36

Under WX, there's WB: Waste Management, WA: Sanitation, and WZ: Other Water Supply, Sanitation and Waste Management (p.ii table of contents; definitions p.34–36). These are the physical services a city's environment depends on, and the only FY17 sectors that cover them.

- WB Waste Management (p.34) names urban work explicitly: "Policy reform related to waste generation, resources recovery, waste management and urban cleanliness," plus cleaning and litter programs "for neighborhoods, public spaces," and "Litter prevention programs for drainage systems."
- WA Sanitation (p.35) covers wastewater treatment at centralized facilities and institutional capacity of sanitation service providers, the other core of city-level environmental lending.
- WZ Other (p.36) is the catch-all for water/sanitation/waste work that fits no specific code, so urban environment projects that don't fit WB or WA still land in WX.

Supporting: [Sector and Theme Operational Coding Remap (22-Feb-17)](https://thedocs.worldbank.org/en/doc/851671563291303937-0290022018/render/SectorandThemeremapv2crosswalk.pdf)

p.15, p.17

- p.17: the 2003–2016 theme list (Old World Bank Theme Codes) has #84 Pollution management and environmental health, so "urban environment" in the pre-FY17 world was pollution/environmental-health work.
- p.11: The Old Theme Code for #84 equally split into New Theme Code 822, 821, and 823
- p.15: 821 = Air Quality Management, 822 = Water Pollution, 823 = Soil Pollution
- p.1 disclaimer: same as the BX section; mapping by documented "rules of thumb."

Proof that Urban environment actually deals with the natual world environment and not something like "vibe of the city"

Example of Urban environment projects:

P007628	SOLID WASTE PILOT,	1986.0

P048587	Solid Waste and Ecological Environment Project, 2000.0

P052594	DROPPED-URBAN ENV MGMT INVES, 2002.0

P057365	DROPPED-IMATACA	2003-05-22, 2003.0

P060684	URBAN ENVIRONMENT, 2001.0


**Therefore**:
```python
URBAN_DEVELOPMENT_SUBSECTOR_REMAP = {
    'YX': ['(Historic)Urban housing'],
    'BX': ['(Historic)Urban management', '(Historic)Other urban development', '(Historic)Urban development adjustment'],
    'WX': ['(Historic)Urban environment']
}
```