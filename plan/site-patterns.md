# What the 73 count sites have in common

> **Old write-up.** This describes `r17_len` (Dec 23 morning), and so do `site_causes.png` and `site_table.csv` in this folder. For the adopted model, see the [progress page](https://jaimewongly.github.io/calgary-traffic/model/): its chart of misses and the table behind it are rebuilt from the adopted run each time the page is built.

*From the current best model (`r17_len`), 4–5 pm, averaged over 5 runs. December 23, 2026.*

![Why count sites miss, by road](site_causes.png)

## The short version

- **37 of 73 sites match their count** (GEH under 5).
- **Almost every miss is the model having too few cars.** 34 of the 36 misses are under the count, and only 2 are over. The model is not making up traffic; it is missing some.
- **One cause covers nearly half the misses: the demand asks for too few cars.** At 17 sites, the trip list we feed the model sends fewer cars past the counter than the City counted. At every one of them, the model delivers almost exactly what it was asked for. So these aren't road or signal problems. The trip list needs fixing, and the refit in progress is aimed at exactly this.
  - **8 of those 17 are on Blackfoot Trail.** That is the single biggest pattern: Blackfoot is under-supplied end to end, often at half to two-thirds of its count.
- **The second cause is the Elbow Drive backlog.** At 11 sites, enough cars are planned, but many of them are still stuck waiting to get in at an entrance, mostly Elbow Dr north (about 1,300 cars by 5 pm). These are spread over Elbow Dr, 42 Ave, Glenmore and Macleod, because traffic from that entrance fans out across the map.
- **6 sites lose cars in a queue on the way.** Most are on Southland Dr, behind the Macleod southbound queue.

## By road type

| Road type | Sites | Passing |
|---|---|---|
| Major road (Macleod Tr) | 14 | 10 (71%) |
| Freeway (Glenmore Tr) | 6 | 4 (67%) |
| Main road (Blackfoot, Elbow, Heritage, 42 and 58 Ave, Southland) | 48 | 21 (44%) |
| Collector (Sifton Blvd, Fairmount Dr, one 58 Ave piece) | 5 | 1 (20%) |

The big roads do best. They carry the most cars, so their trip lists were fitted best. The smaller the road, the more its count depends on a few side streets that the trip list gets wrong.

## By road

| Road | Passing | What goes wrong |
|---|---|---|
| Macleod Tr | 10 of 14 | Cars stuck at the Elbow and Southland entrances (2); one queue; one too high |
| Heritage Dr | 6 of 8 | Too few cars asked for (2). One of them, the eastbound exit at 6 St, can't be used at all yet |
| 58 Ave | 4 of 5 | One collector piece is short in the demand |
| Glenmore Tr | 4 of 6 | Westbound cars that come from the Elbow entrance backlog |
| Blackfoot Tr | 6 of 14 | **Too few cars asked for, all 8 misses** |
| Elbow Dr | 2 of 10 | All three causes. Sifton eastbound gets no cars at all |
| Southland Dr | 2 of 8 | Mostly the Macleod southbound queue |
| 42 Ave | 2 of 6 | Mostly the Elbow backlog |
| Fairmount Dr | 1 of 2 | Too few cars asked for |

## Things that turned out *not* to matter

- **Distance to a signal.** Sites within 150 m of a signal pass 46% of the time, and sites farther away 56%. That's not a strong pattern.
- **Being an entrance site.** The 5 sites on a road entering the map pass 2 of 5 times. The two that miss, on Southland Dr (SOUTHL8 B) and Elbow Dr (ELBOW3 B), miss badly. But 5 is too few to call it a pattern, and both misses are explained by the causes above.

## Two sites that can't pass yet, and why

- **Heritage Dr eastbound at 6 St (HERITAGE5 A):** the model doesn't recognise that road as a way out of the map, so no trip can end there. It gets 0 cars against a count of 781. The fix is with the demand helper.
- **Sifton Blvd eastbound (SIFTON1 B):** 0 planned against a count of 653. Same story; it's in the Elbow fix.

## The full table

"Model" is the 5-run average. "Runs passed" is how many of the 5 runs got that site within GEH 5.

| Site | Road | Type | Counted | Model | GEH | Runs passed | Entrance | Nearest signal | Why |
|---|---|---|---|---|---|---|---|---|---|
| 42AVS2 A | 42 Ave | main road | 1,078 | 707 | 12.4 | 0/5 |  | 58 m | stuck at an entrance |
| 42AVS2 B | 42 Ave | main road | 1,122 | 1,088 | 1.0 | 5/5 |  | 58 m | passes |
| 42AVS2A A | 42 Ave | main road | 825 | 553 | 10.4 | 0/5 |  | 120 m | stuck at an entrance |
| 42AVS2A B | 42 Ave | main road | 935 | 906 | 1.0 | 5/5 |  | 120 m | passes |
| 42AVS2B A | 42 Ave | main road | 644 | 368 | 12.3 | 0/5 |  | 93 m | stuck at an entrance |
| 42AVS2B B | 42 Ave | main road | 940 | 455 | 18.4 | 0/5 |  | 96 m | demand asks for too few |
| 58AVS2A A | 58 Ave | main road | 588 | 581 | 0.3 | 5/5 |  | 50 m | passes |
| 58AVS2A B | 58 Ave | main road | 952 | 952 | 0.0 | 5/5 |  | 17 m | passes |
| 58AVS2B A | 58 Ave | main road | 1,010 | 995 | 0.5 | 5/5 |  | 72 m | passes |
| 58AVS2B B | 58 Ave | main road | 934 | 941 | 0.2 | 5/5 |  | 72 m | passes |
| 58AVS3 A | 58 Ave | collector | 729 | 375 | 15.1 | 0/5 |  | 126 m | demand asks for too few |
| BLACKF2A A | Blackfoot Tr | main road | 1,506 | 515 | 31.2 | 0/5 |  | 239 m | demand asks for too few |
| BLACKF2A B | Blackfoot Tr | main road | 1,690 | 1,388 | 7.7 | 0/5 |  | 220 m | demand asks for too few |
| BLACKF3 A | Blackfoot Tr | main road | 1,318 | 1,348 | 0.8 | 5/5 |  | 247 m | passes |
| BLACKF3 B | Blackfoot Tr | main road | 1,972 | 1,855 | 2.7 | 5/5 |  | 177 m | passes |
| BLACKF4 A | Blackfoot Tr | main road | 1,410 | 1,369 | 1.1 | 5/5 |  | 262 m | passes |
| BLACKF4 B | Blackfoot Tr | main road | 2,820 | 2,261 | 11.1 | 0/5 |  | 11 m | demand asks for too few |
| BLACKF5 A | Blackfoot Tr | main road | 1,227 | 1,138 | 2.6 | 5/5 |  | 473 m | passes |
| BLACKF5 B | Blackfoot Tr | main road | 4,225 | 2,696 | 26.0 | 0/5 |  | 270 m | demand asks for too few |
| BLACKF6 A | Blackfoot Tr | main road | 1,309 | 602 | 22.9 | 0/5 |  | 97 m | demand asks for too few |
| BLACKF6 B | Blackfoot Tr | main road | 2,921 | 1,858 | 21.7 | 0/5 |  | 90 m | demand asks for too few |
| BLACKF7 A | Blackfoot Tr | main road | 975 | 825 | 5.0 | 2/5 |  | 234 m | passes |
| BLACKF7 B | Blackfoot Tr | main road | 2,503 | 2,208 | 6.1 | 0/5 |  | 284 m | demand asks for too few |
| BLACKF8 A | Blackfoot Tr | main road | 727 | 463 | 10.8 | 0/5 | yes | 309 m | demand asks for too few |
| BLACKF8 B | Blackfoot Tr | main road | 1,529 | 1,482 | 1.2 | 5/5 |  | 361 m | passes |
| ELBOW3 A | Elbow Dr | main road | 589 | 517 | 3.1 | 5/5 |  | 84 m | passes |
| ELBOW3 B | Elbow Dr | main road | 867 | 151 | 31.7 | 0/5 | yes | 85 m | stuck at an entrance |
| ELBOW4 A | Elbow Dr | main road | 1,625 | 150 | 49.5 | 0/5 |  | 100 m | demand asks for too few |
| ELBOW4 B | Elbow Dr | main road | 1,105 | 883 | 7.0 | 1/5 |  | 99 m | queue on the way |
| ELBOW5 A | Elbow Dr | main road | 1,162 | 971 | 5.9 | 0/5 |  | 12 m | queue on the way |
| ELBOW5 B | Elbow Dr | main road | 1,568 | 1,109 | 12.5 | 0/5 |  | 45 m | stuck at an entrance |
| ELBOW6 A | Elbow Dr | main road | 941 | 941 | 0.0 | 5/5 |  | 156 m | passes |
| ELBOW6 B | Elbow Dr | main road | 1,425 | 1,133 | 8.2 | 0/5 |  | 158 m | stuck at an entrance |
| SIFTON1 A | Elbow Dr | collector | 653 | 365 | 12.7 | 0/5 |  | 365 m | demand asks for too few |
| SIFTON1 B | Elbow Dr | collector | 653 | 0 | 36.1 | 0/5 |  | 365 m | demand asks for too few |
| FAIRMOUNT2 A | Fairmount Dr | collector | 344 | 194 | 9.2 | 0/5 |  | 55 m | demand asks for too few |
| FAIRMOUNT2 B | Fairmount Dr | collector | 1,000 | 1,069 | 2.1 | 5/5 |  | 90 m | passes |
| GLENMORE10 A | Glenmore Tr | freeway | 5,099 | 4,927 | 2.4 | 5/5 |  | 426 m | passes |
| GLENMORE10 B | Glenmore Tr | freeway | 4,521 | 4,521 | 0.0 | 5/5 | yes | 474 m | passes |
| GLENMORE7 A | Glenmore Tr | freeway | 4,045 | 4,045 | 0.0 | 5/5 | yes | 25 m | passes |
| GLENMORE7 B | Glenmore Tr | freeway | 3,587 | 3,255 | 5.7 | 0/5 |  | 8 m | stuck at an entrance |
| GLENMORE8 A | Glenmore Tr | freeway | 5,772 | 5,493 | 3.7 | 5/5 |  | 167 m | passes |
| GLENMORE8 B | Glenmore Tr | freeway | 5,119 | 4,553 | 8.1 | 0/5 |  | 106 m | stuck at an entrance |
| HERITAGE2 A | Heritage Dr | main road | 743 | 743 | 0.0 | 5/5 |  | 17 m | passes |
| HERITAGE2 B | Heritage Dr | main road | 1,003 | 982 | 0.7 | 5/5 |  | 48 m | passes |
| HERITAGE3 A | Heritage Dr | main road | 888 | 862 | 0.9 | 5/5 |  | 191 m | passes |
| HERITAGE3 B | Heritage Dr | main road | 1,148 | 1,021 | 3.9 | 4/5 |  | 168 m | passes |
| HERITAGE4 A | Heritage Dr | main road | 775 | 674 | 3.8 | 5/5 |  | 288 m | passes |
| HERITAGE4 B | Heritage Dr | main road | 1,359 | 1,382 | 0.6 | 5/5 |  | 287 m | passes |
| HERITAGE5 A | Heritage Dr | main road | 781 | 0 | 39.5 | 0/5 |  | 12 m | demand asks for too few |
| HERITAGE5 B | Heritage Dr | main road | 1,061 | 771 | 9.6 | 0/5 |  | 52 m | demand asks for too few |
| MACLEOD12 N | Macleod Tr | major road | 1,926 | 1,838 | 2.0 | 5/5 |  | 45 m | passes |
| MACLEOD12 S | Macleod Tr | major road | 2,786 | 2,677 | 2.1 | 5/5 |  | 13 m | passes |
| MACLEOD13 N | Macleod Tr | major road | 1,760 | 1,717 | 1.0 | 5/5 |  | 14 m | passes |
| MACLEOD13 S | Macleod Tr | major road | 2,546 | 2,451 | 1.9 | 5/5 |  | 69 m | passes |
| MACLEOD13A N | Macleod Tr | major road | 1,561 | 1,812 | 6.1 | 0/5 |  | 52 m | too many cars |
| MACLEOD13A S | Macleod Tr | major road | 2,258 | 2,058 | 4.3 | 5/5 |  | 68 m | passes |
| MACLEOD14 N | Macleod Tr | major road | 1,793 | 1,722 | 1.7 | 5/5 |  | 57 m | passes |
| MACLEOD14 S | Macleod Tr | major road | 2,594 | 2,319 | 5.6 | 0/5 |  | 24 m | stuck at an entrance |
| MACLEOD15 N | Macleod Tr | major road | 1,606 | 1,580 | 0.7 | 5/5 |  | 137 m | passes |
| MACLEOD15 S | Macleod Tr | major road | 2,885 | 2,639 | 4.7 | 4/5 |  | 20 m | passes |
| MACLEOD16 N | Macleod Tr | major road | 1,510 | 1,357 | 4.1 | 5/5 |  | 21 m | passes |
| MACLEOD16 S | Macleod Tr | major road | 2,290 | 1,256 | 24.5 | 0/5 |  | 17 m | queue on the way |
| MACLEOD17 N | Macleod Tr | major road | 1,900 | 1,856 | 1.0 | 5/5 |  | 209 m | passes |
| MACLEOD17 S | Macleod Tr | major road | 2,580 | 2,050 | 11.0 | 0/5 |  | 142 m | stuck at an entrance |
| SOUTHL5 A | Southland Dr | main road | 1,091 | 823 | 8.7 | 0/5 |  | 101 m | stuck at an entrance |
| SOUTHL5 B | Southland Dr | main road | 1,339 | 1,151 | 5.3 | 2/5 |  | 120 m | queue on the way |
| SOUTHL6 A | Southland Dr | main road | 738 | 551 | 7.4 | 0/5 |  | 303 m | queue on the way |
| SOUTHL6 B | Southland Dr | main road | 962 | 1,137 | 5.4 | 2/5 |  | 250 m | too many cars |
| SOUTHL7 A | Southland Dr | main road | 857 | 637 | 8.0 | 0/5 |  | 13 m | queue on the way |
| SOUTHL7 B | Southland Dr | main road | 1,087 | 1,081 | 0.2 | 5/5 |  | 149 m | passes |
| SOUTHL8 A | Southland Dr | main road | 815 | 796 | 0.7 | 5/5 |  | 13 m | passes |
| SOUTHL8 B | Southland Dr | main road | 1,697 | 611 | 32.0 | 0/5 | yes | 87 m | demand asks for too few |

Made by `scripts/site_table.py r17_len`; the raw numbers are in `plan/site_table.csv`.
