# Строения: концепты-разрезы и планы интерьеров

Каталог и описания — [docs/19_buildings_and_interiors.md](../../19_buildings_and_interiors.md).

- `bld-*.jpg` — AI-концепты строений (изометрический разрез, без текста). Хранятся прямо в Git, без LFS (`.gitattributes`).
- `plans/*.svg` — поэтажные планы интерьеров с русскими подписями, сетка 1 клетка = 4 м. **Сгенерированы** `tools/building-plans/make_plans.py` из `tools/building-plans/buildings.json`; править спеку и перезапускать скрипт, SVG руками не трогать.

| Файл | Строение (id в каталоге) | Поселение |
|---|---|---|
| `bld-station-kit.jpg` | Станция стандарта (`arch-station`) | все регионы |
| `bld-synod-quiet-chapel.jpg` | Молельня Синода (`arch-chapel`) | все регионы; на шпиле Печать Ковчега (перерисовано) |
| `bld-stuzhen-infirmary-hall.jpg` | Лазаретный зал (`w-stuzhen-infirmary`) | Стужень |
| `bld-kapishche-reliquary-spire.jpg` | Шпиль-реликварий (`w-kapishche-spire`) | Капище Углей |
| `bld-dunes-caravanserai.jpg` | Караван-сарай (`w-dunes-caravanserai`) | Кайма ржавых дюн |
| `bld-lowlands-echo-house.jpg` | Эхо-дом (`w-lowlands-echo-house`) | Грибные низины |
| `bld-walt-podmostki-birdhouse.jpg` | Дом-скворечник (`e-walt-podmostki-birdhouse`) | Валт, Подмостки |
| `bld-pristan-canal-crane-house.jpg` | Канальный дом (`e-pristan-canal-house`) | Мглистая Пристань |
| `bld-steppe-mill-tower.jpg` | Мельница-башня с жилым кольцом (`e-steppe-mill`) | Степь Колесниц |
| `bld-marsh-stilt-house.jpg` | Свайный дом (`e-marsh-stilt-house`) | Туманные марши |
| `bld-tavern.jpg` | Таверна — постоялый двор (`arch-tavern`) | все регионы |
| `bld-forge.jpg` | Кузня-мастерская (`arch-forge`) | все регионы |
| `bld-barony-keep.jpg` | Донжон барона (`w-barony-keep`) | Вольные Баронства |
| `bld-walt-exchange.jpg` | Биржевой зал и Великие весы (`e-walt-exchange`) | Валт, Подворье Весов; на доске котировок псевдо-буквы |
| `bld-walt-iron-gate-shed.jpg` | Дебаркадер Железных Врат (`e-walt-iron-gate-shed`) | Валт, Железные Врата |
| `bld-steppe-kopna.jpg` | Дом-копна (`e-steppe-kopna`) | Степь Колесниц |
| `bld-marsh-pump-station.jpg` | Насосная станция (`e-marsh-pump`) | Туманные марши |
| `bld-gov-chambers.jpg` | Казённые палаты (`e-gov-chambers`) | губернский город |
| `bld-stuzhen-turf-house.jpg` | Дерновый дом (`w-stuzhen-turf-house`) | Стужень |
| `bld-bor-izba.jpg` | Изба-пятистенок (`w-bor-izba`) | Пепельный бор |
| `bld-bor-tar-kiln.jpg` | Смолокурня (`w-bor-tar`) | Пепельный бор, Смоляной хутор |
| `bld-dunes-headframe-crab.jpg` | Надшахтное «Краб» (`w-dunes-headframe`) | Кайма ржавых дюн; копёр не похож на «краба» |
| `bld-lowlands-boiling-house.jpg` | Выпарной цех (`w-lowlands-boiling`) | Грибные низины |
| `bld-barony-pirate-tavern.jpg` | Трактир-склад бухты (`w-barony-pirate-tavern`) | Вольные Баронства |
| `bld-pristan-fire-redoubt.jpg` | Пожарный редут (`e-pristan-fire-redoubt`) | Мглистая Пристань; звезда неправильная |
| `bld-pristan-customs-redoubt.jpg` | Таможня-редут (`e-pristan-customs`) | Мглистая Пристань |
| `bld-oko-lake-monastery.jpg` | Молельня-монастырь (`e-oko-monastery`) | Око |
| `bld-crossing-culvert-portal.jpg` | Портал дюкера (`e-crossing-portal`) | Переправа |
| `bld-crossing-island-fort.jpg` | Островная станция-форт (`e-crossing-island-fort`) | Переправа |
| `bld-gov-blast-furnace.jpg` | Доменный цех (`e-gov-foundry`) | губернский заводской город |
| `bld-walt-cathedral.jpg` | Собор Латунного Престола (`e-walt-cathedral`) | Валт, Латунный Престол; Печать на навершиях, шпили 2+2 вместо 4 |
| `bld-walt-guild-court.jpg` | Цеховое подворье (`e-walt-guild-court`) | Валт, Подворье Весов |
| `bld-kapishche-ostrog.jpg` | Фронтовой острог (`w-kapishche-ostrog`) | Капище Углей, скин Державы |
| `bld-kapishche-pilgrim-hostel.jpg` | Дом паломников (`w-kapishche-hostel`) | Капище Углей |
| `bld-dunes-terrace-house.jpg` | Дом-терраса с парусом (`w-dunes-terrace-house`) | Кайма ржавых дюн |
| `bld-stuzhen-water-forge.jpg` | Водобойная кузня (`w-stuzhen-water-forge`) | Стужень |
| `bld-stuzhen-chain-tower.jpg` | Башня цепи-бона (`w-stuzhen-chain-tower`) | Стужень, Морские ворота |
| `bld-post-telegraph.jpg` | Почта-телеграф (`arch-post`) | города ранга 3+; без окружения |
| `bld-cutter-den.jpg` | Тайник Резчиков (`arch-cutter-den`) | трущобы, порты |
| `bld-gov-workers-barracks.jpg` | Рабочий барак (`e-gov-workers-barracks`) | губернский заводской город |
| `bld-tinker-infirmary.jpg` | Лазарет Жестянщиков, малый (`arch-infirmary`) | все поселения ранга 2+ |
| `bld-shop-house.jpg` | Дом-лавка (`arch-shop`) | все поселения |
| `bld-warehouse-contracts.jpg` | Склад-пакгауз с конторой (`arch-warehouse`) | станции, порты |
| `bld-guard-barracks.jpg` | Дозорная-казарма (`arch-guard`) | восточный скин Державы |
| `bld-bor-raft-office.jpg` | Сплавная контора (`w-bor-raft-office`) | Пепельный бор |
| `bld-walt-quiet-chapel.jpg` | Часовня «тихого кольца» (`e-walt-quiet-chapel`) | Валт, Престол; Печать, кольцевой резонатор; Жилы показаны как при поломке |
| `bld-pristan-raft-tavern.jpg` | Кабак на плоту (`e-pristan-raft-tavern`) | Мглистая Пристань, Сваи |
| `bld-steppe-fort-station.jpg` | Станция-крепость (`e-steppe-fort-station`) | Степь Колесниц; стены понижены, бастионы ещё округлые |
| `bld-marsh-peat-oven.jpg` | Торфяная печь-амбар (`e-marsh-peat-oven`) | Туманные марши |
| `bld-synod-seal.jpg` | Печать Ковчега — знак Синода | канон [18 §1.5](../../18_building_style_guide.md) |
| `bld-artel-sign.jpg` | «Колокол в петле» — знак Дорожной артели «Вечный Состав» | канон [18 §1.5](../../18_building_style_guide.md) |
| `bld-home-lineman-hut.jpg` | Будка обходчика (`home-lineman-hut`) | жильё игрока, магистраль |
| `bld-home-bor-homestead.jpg` | Хутор-усадьба (`home-bor-homestead`) | жильё игрока, Пепельный бор |
| `bld-home-stuzhen-workshop.jpg` | Дом-мастерская Жестянщика (`home-stuzhen-workshop`) | жильё игрока, Стужень |
| `bld-home-pristan-boat-flat.jpg` | Квартира над лодочным сараем (`home-pristan-boat-flat`) | жильё игрока, Пристань |
| `bld-home-walt-mansion.jpg` | Особняк Подворья (`home-walt-mansion`) | жильё игрока, Валт |
| `bld-home-podmostki-nook.jpg` | Угол в Подмостках (`home-podmostki-nook`) | жильё игрока, Валт |
| `bld-home-vein-den.jpg` | Дом на Жиле (`home-vein-den`) | жильё игрока, низины и окраины |
| `bld-home-barony-tower.jpg` | Башня-усадьба фронтира (`home-barony-tower`) | жильё игрока, Баронства |
| `bld-home-steppe-wintering.jpg` | Зимовник с загоном (`home-steppe-wintering`) | жильё игрока, степь |
| `bld-home-marsh-stilt.jpg` | Свайная хижина с садком (`home-marsh-stilt`) | жильё игрока, марши |
| `bld-home-dunes-cellar.jpg` | Подземный дом в дюнах (`home-dunes-cellar`) | жильё игрока, дюны |
| `bld-home-oko-cell.jpg` | Келья паломника (`home-oko-cell`) | жильё игрока, Око |

Перегенерация планов:

```bash
python3 tools/building-plans/make_plans.py          # SVG + каталог в доке 19
python3 tools/building-plans/make_plans.py --check  # только проверка спеки
```
