# Чернокорье · верхний город, баронская резиденция и гражданские террасы

**Статус:** проект фактической ручной привязки для отдельной карты `Chernokorye_RebuildCandidate`, без монтажа/замены принятых ассетов. Владелец разрешил полную реконструкцию старых террас; сохраняем историческую асимметрию, читаемую роль большого богатого баронского поместья, существующие утверждённые дома/адреса и транспортные связи. Не переносим синтетический атлас напрямую и не удваиваем старый меш. Первый участок стены 18 м проверяется отдельно; этот лист не утверждает весь новый пояс.

## Визуальный ориентир

- `docs/assets/references/w04-city-crown.png` — основная читаемость: каменный дворец/укрепление доминирует над сложными уступами, аркады печей и крупный промышленный зал ниже, детали меди/дымовых шахт локальны; узкая мощёная улица и живые фасады на первом плане. Не переносить случайный цвет светящихся трещин/количество дымоходов в канон.
- `w04-c01-terraces.png` — крупное жилое поместье с кровлями и отдельными башнями, не квадратная глухая коробка; зелёная пологая сторона и каменный крутой борт, видимая последовательность лестниц/дворов. Использовать пропорциональную иерархию, не воспроизводить условное число домов.
- `w04-c1-smeltery.png` — открытые производственные галереи с понятным проходом/основанием, печи видны через арки, не сплошной блок. Реальный карьерно-складской подъём закрыт от жилых окон. Слева от входящего (взгляд к местному −X) находится +Y крутой промышленный склон; справа −Y более мягкие садовые террасы.

## Аудит готовых Crown ассетов (источник и фактические UAsset существуют)

Каталог `/Game/HOE/World/West/Chernokorye/{Keep,Base,Rim}` уже содержит UAssets. Исходные `.json.gz` + `manifest.json` найдены в `tools/art/w04/rebuild/`. Прочитаны архивные реальные вершины/треугольники, не только названия. Манифесты используют baked synthetic project coordinates, все instances xyz0/yaw0/scale1. **Не импортировать заново и не менять общие меши.**

| Группа | Реальные исходные границы по проекту, м / tri | Вывод |
|---|---|---|
| KeepNorth3 Stone/Trim + North7 Stone/Trim | X4.66..339.34; Y−24.34..−8.66; Z6..63.65; 306/10960 и360/12116 tris | Слитые башни и 335-метровая задняя куртина. Не помещаются в реальный верхний пояс шириной около150м; верх63.65−6=57.65м затмит дворец. Не ставить. Новый 18м Forgebox пояс выполняет эту функцию. |
| KeepFlank0/1 Stone/Trim | X4.16..66.34 и277.66..339.84, Y−10.5..39.84; Z6..40/41; 198/7660 каждый | Слитые дальние фланги, башни, стены и небольшие гарнизонные корпуса. При переносе целиком уходят примерно на ±110–166м от оси. Не ставить. Нужны отдельные новые guard/service корпуса на реальном дворе. |
| KeepDonjon Stone/Trim | X142.918..201.082, Y−11.547..25.125, Z6..45.995; 360+7332 tris | Хорошая композиционная ось, высокий зал/скатная кровля; корпус построен solid boxes, окна темные панели/накладной декор, нет проверяемых помещений. Только внешний объемный preview до нового игрового shell. |
| KeepPalace Stone/Trim | X116.734..227.266, Y5.791..40.615, Z6..47.44;186+13192 tris | Разновысокие крылья и башни, богатые витражи, карнизы, флаги; solid boxes внутри. Только preview силуэта. |
| KeepGate Stone/Trim | X144.897..199.103, Y32.659..40.361, Z6..20.65;3736+3172 tris | Открытые арочные клуатры по source topology, но actual 70×180 clearance ещё не проверена. Внутренний дворцовый проход, НЕ внешний модуль ворот Forgebox. |
| BaseTerrain | X−.055..345.055 / Y−25..536 / Z−90..7.265;32520 tris complex | Толстые 345×561м слитые плиты до −90м, перекроют реальный рельеф, пещеру и двор. Не ставить. |
| BaseArcades | X102.88..240.12 / Y63.065..286.105 / Z−52..7.015;8928 tris complex | Бейк нескольких ярусов; исходный ритм арок полезен художнику, но непригоден как единый actual mesh. |
| BaseFoundry | X0.2..344.3 / Y151.02..176.925 / Z−34..−14;14496 tris complex | Полоса арок345м, не совпадает с реальными 4 печами X126..177 и локальной шахтой/лифтом. Разделить на модули, не ставить целиком. |
| BaseForges | X11.952..334.051 / Y154.942..169.9 / Z−34..32;9676 tris complex | Разнесённые синтетические печи/дымовые оголовки, не использовать без отдельной реальной схемы. |
| RimHills, RimCliff, RimGate | Hills ~1471×1687м / Z−125..386; Cliff X−27.9..372.45/Y−47.7..536 / Z−105..14.94; Gate X11.56..336.44/Y83.14..256.1; 21760/7612/11940 tris, `collision:none` | Только сценические декорации синтетической карты, не опора для реального игрока/дороги. Не класть поверх реального Landscape/не считать скальной коллизией. |
| Upper source | `tools/art/w04/rebuild/Upper/upper.py` читает 48 корпусов U1-U6 (87 адресов) +6 подсобных из synthetic atlas; нет экспортного manifest или Upper UAssets | Не готовый набор. Нужны отдельные объёмные жилые/общественные фасады и интерьеры, привязанные к новым реальным террасам. |

Stone-роли имеют source complex collision, Trim — no collision. Это **не подтверждение игровых интерьеров/проходов**. Манорские Stone core нарисованы полными box-объёмами; украшения окон и дверей лежат на внешней поверхности, не вырезаны как проходимые проёмы. Список missing: самостоятельный exterior shell с открытыми дверями/стеклом, floors/stairs, roof, structural arcade and accessible courtyard; резиденция (приёмный зал, private rooms, service stairs, archive), kitchen/service wing, stables, guardhouse, chapel courtyard, тренировочные пропсы; отдельно каменные civic halls U1, residential stair-access buildings U2/U3, функциональные foundry арки/опоры. Разделить декор и collision, не клепать новые фасады на несущую solid box в финальной версии. Для визуальной нитки можно использовать уже созданный модульный 18м fortress wall/дорожные наборы Forgebox; не менять их accepted 0.30 assets.

## Ручная посадка центрального ансамбля — без изменения масштаба

Историческая реальная система: C1 anchor `(-2314473.0435799686,-905127.9978263649,11962.567521171895)см`, yaw102.354454°. Local +X вниз к воротам. Для трёх **только центральных** пар `KeepDonjon`, `KeepPalace`, `KeepGate` (Stone + Trim) предлагаем один общий rigid transform из synthetic metric source в local city: `X=sourceY-88.5`, `Y=172-sourceX`, `Z=sourceZ-6`. Реальный UE actor origin всех шести: `(-2329381.201,-917453.148,11362.568)см`, yaw **12.354454°**, scale **1,1,1**. Позиция выглядит далеко от здания, потому что mesh coordinates уже baked; не применять смещение второй раз. Каменный задний зал и фронтальная жилая часть занимают старый визуальный центр X≈−88.3, клуатр обращён к главной площади x−52, внешний проход x36. Шесть акторов в фазе preview только, согласовать после actual survey. Не спавнить весь Keep, Base, Rim.

| Объём | local bbox X/Y, м | Верх от C1 | Почему |
|---|---|---:|---|
|Donjon|X−100.047..−63.375, Y−29.082..+29.082|39.995м|Главный высокий зал на старом силуэте, без задней 335м куртины|
|Palace|X−82.709..−47.885, Y−55.266..+55.266|41.44м|Два разных крыла/башни, ниже/выше по кровле|
|Internal Gate/cloisters|X−55.841..−48.139, Y−27.103..+27.103|14.65м|Отдельная открытая галерея входа, не внешний воротный блок|

Общий footprint X−100.047..−47.885/Y±55.266, высота41.44м; новый 18м Fortress wall parameter даёт наблюдательную башню до36.56м. Резиденция остаётся примерно на4.88м выше башни, в исходном городе реальный Hall bounds до42м — близкий визуальный масштаб. Не добавлять North7 высотой57.65м. В правой стороне ближайшее Palace bbox к первому фактическому отрезку стены ≈11м до оси, стартовой башне≈18м; реальная collision/mesh clearance после preview обязательна. Архивная сетка footprint Manor содержала299 проб, из231 Landscape попадания −0.2..0м, остальные — старые C1 стены/часовня: требуется живой Landscape-only обмер на новой кандидатной карте. Old production Province_West не изменяется.

## Двор и общие функции

Ручные прямоугольники — проектные конверты, не утверждённые контуры застройки, стены и дорожки уточняются по реальному обмеру. Local X вниз к воротам, +Y левый промышленный склон. Все отметки около Z0 м, точный новый floor datum после survey.

| Место | Local XY bounds м / назначение | Визуальная ось |
|---|---|---|
|Процессуальный двор|X−47..+24, Y−12..+12; без построек поперёк, ширина24м|Большой зал и клуатр видны из внешних ворот x36|
|Служебный двор|X−42..+10, Y+25..+56; слева|Подвоз к кухне и прислуге отдельным проходом по +Y, не через приёмный зал|
|Жилые слуги/кухня|X−40..−20, Y+42..+56; 20×14м, 2–3 этажа|Отдельная дверь во двор, дым не в окна резиденции|
|Стабильный флигель/склад|X−12..+8, Y+42..+56; 20×14м|Тележка/конюшня, вид на хозяйственный выезд|
|Караулка|X8..25, Y+22..+35; 17×13м, 2 этажа|Смотрит на внешний gate; не выталкивает проход в горло|
|Тренировочная площадка|X−39..−10, Y−30..−14; 29×16м|Небольшой открытый двор с навесом/мишенью, не новый крепостной бастион|
|Часовня|X−3..17, Y−55..−34; 20×21м|Якорь правого двора; можно использовать отдельную проверенную W05 chapel art только после actual габаритов/интерьера, не собирать её сквозь дворец|
|Правый сад|X−42..−18, Y−61..−34; тихий плодовый двор|Низкая стена, шпалера, лестница в более пологий садовый борт; не закрывать wall deck/башню|

Пример абсолютных центров: rear hall `(-2312710.688,-914108.900,11962.568)см`; internal cloister `(-2313360.457,-910207.580,11962.568)`; forecourt `(-2314152.105,-906593.262,11962.568)`; guard `(-2317550.537,-904164.134,11962.568)`; chapel `(-2310227.023,-903481.393,11962.568)`. Эти координаты — кандидаты, не спавнить до верификации рельефа/ширины проходов.

## Новый верхний гражданский/жилой пояс, не прежние три плоские плиты

Архивные пятиметровые реальные Landscape пробы показывают: на x60 центральная земля около−2м; x80 около−21, x100−29.5, x146 около−42.12 по actual live survey. Старые полы +0.091/−5/−10 потребовали бы под новым городом сплошные подпорные объемы до25–32м. Вместо этого разделить жилой/гражданский ряд на меньшие полки по рельефу и отдельную промышленную галерею. 3м-запросы к архивной 5м сетке (nearest) дают следующие предварительные fill/cut, не подменяют фактический новый terrain-only survey.

| Полка | Local bounds X/Y, м | Z пола, м | Архив Z / fill / cut м | Программа |
|---|---|---:|---|---|
|U1 Right|45..62 / −48..−12|−2.5|−4.8..0;2.3/2.5|Приёмная управы, картографы, спокойный публичный дворик, дорогое жильё выше лавки|
|U1 Left|45..60 / +12..+43|−2.5|−4.3..0;1.8/2.5|Архив, стража, конторы, отдельная доставка; непрерывный тротуар|
|U2 Right high|74..82 / −52..−14|−17|−20.3..−14.6;3.3/2.4|Небольшой верхний жилой ряд с лестницей/дворами|
|U2 Right low|83..94 / −52..−14|−23|−25.5..−19.3;2.5/3.7|Лазарет/аптека или тихое жильё, наружная галерея|
|U2 Left high|74..82 / +14..+41|−20|−25.1..−15.8;5.1/4.2|Общественные помещения/школа и постоялый двор, не заводской дым|
|U2 Left low|84..94 / +14..+41|−28|−31.6..−25.3;3.6/2.7|Отдельный доступ к служебной галерее, склад небольшого инвентаря|
|U3 Right high|98..118 / −52..−14|−29|−31.4..−24.8;2.4/4.2|Жилой ряд работников, двор с независимым лестничным выходом|
|U3 Right low|120..137 / −52..−14|−35|−38.2..−31.7;3.2/3.3|Жильё смены, связь с садом, рабочий проход вниз|
|U3 Left industrial gallery|118..190 / +14..+45|−26.5|−47.2..−36.2;20.7/0|**Не сплошной fill.** Аркады, опоры и защищённая галерея над складской пещерой; разгрузка, четыре печи, видимая конструкция. Ни жилья над шахтами, ни случайной декоративной заглушки.|

Между полками не сплошные непроходимые вертикали: публичный центральный спуск от внешних ворот X36/Y0/Z0 через X55 Z−1, X66 Z−6, X77 Z−14, X90 Z−23, X110 Z−28. Это точки связи, не прямая рампа; развернуть лестницы с отдельными площадками, рабочий минимум 3–4м ширины, капсулы 70×180, не направлять повозку по лестнице. На X110 раздельный выход вправо к жилью/саду, влево к промышленной галерее на −26.5 и пошлинному проходу X194. Точные отметки связей выбрать после actual cross-section, сохранить непрерывность и не закрывать лестницы боковыми входами. Все 87 верхних адресов сохраняются в новой ведомости; не объявлять эти первые полки окончательным размещением всех 48 старых синтетических корпусов. Расставлять новые здания компактно, но не закрывать дворы, арки, дымоходы и пути эвакуации.

Левый производственный борт: сохранить road `ore` X153..401/Y100, уровень склада−33.15, подъёмник X151.5,Y85 с подъёмом к плавильне/галерее−26.5, четыре реальные шахты X126,143,160,177/Y54, top actual−7.86. Предусмотреть открытый технологический зазор по Y≈46..65 (точный после реального roof/shaft survey), своды и опоры не сквозь пещеру. Исторический нижний портал X190.4..196, Z−26.5 и верхняя военная связь−14 — независимые; никакого переноса склада в сад. Правый садовый борт: сохранить `garden`/`orchard` дорожные связи Y≈−98..−116, реальные old capsule sweeps orchard0/18 blocked, garden3/25 terrain в конце требуют локального профиля, не уничтожения. Сады дробить на небольшие площадки над подпором с видимым стоком/лестницей, не зеркально копировать левый скальный массив.

## Ракурсы для первого actual lookdev

Все координаты local m; преобразование тем же C1 anchor. Это камера/точка взгляда, не обязательная безопасная точка появления игрока.

- Вход с нижней дороги `(421,0,-67.2) -> (-73.5,0,17)` — зритель смотрит вверх по −X; левый индустриальный +Y и правые сады −Y должны читаться раздельно, дворец выше стен.
- Перед баронским двором `(18,0,2) -> (-73.5,0,14)` — открытая ось через клуатр, арка/рельеф, ни одна служебная постройка не перекрывает вход.
- Стена 18м, первый реальный сегмент `(-68,-70,18.0) -> (-82,-25,20)` — смотреть внутрь от настила, оценить фактическую дистанцию до крыла, а не только внешний силуэт.
- Левый производственный flank `(220,+85,-29) -> (145,+54,-12)` — обзор арок, склада/подъёмника, слоистая реальная скала; производственная арка не закрыта.
- Правый сад `(105,-95,-11.4) -> (-73.5,0,17)` — близко к старой garden дороге, показать полки/зелень и мягкий спуск; не использовать как игрока до актуальной трассы.
- Общий дальний кадр `(280,-180,40) -> (-65,0,10)` — неровные ярусы, богатая резиденция, промышленная нижняя часть, контраст масштаба.

## Следующий безопасный шаг

Source-only `tools/ue-editor/survey_chernokorye_upper_manor_candidate.py`, AST PASS SHA256 `564346A5087951FC29C274F9D437A9E6D19F315B749F4FC7BB9857738F44FE81`. Точный loaded map `/Game/HOE/Maps/Chernokorye_RebuildCandidate` и env `HOE_CHERNOKORYE_UPPER_SURVEY_AUTHORIZED=1`, `..._MAP`, новый D `..._REPORT`. ≤5м terrain-only/top traces по18 ручным конвертам, actual loaded Crown UAsset bounds/triangles/materials против исходных gzip, инвентарь нового 18м wall и других candidate actors. Не грузит карты, не спавнит/не изменяет, не сохраняет. Редактор пока не запускался. После этого согласовать с root временный визуальный preview только шести Keep центральных мешей (если actual bounds/terrain совпали), no final collision/interior claim. Новый полный manor asset отдельно, а не растягивать baked North/Flank/Base/Rim. Монтировать новый верхний ряд **после** фактической привязки нижнего гражданского/скального/пешеходного профиля и согласования общего вида с пользователем.
## Новый асимметричный концепт и корректировка двора

`docs/assets/references/w04-chernokorye-asymmetric-city-concept-20261229.png` — новая иллюстрация на основе точного исторического направления владельца, **не финально утверждённые визуальные/размерные координаты**. Просмотрена. Читаемость сильнее прежних двух рефов: левый скальный вход с действующим рудным путём и вертикальным подъёмником; за ним открытые своды печей и остеклённый промышленный зал; справа садовые площадки, на более высоком правом уступе видна караульная/тренировочная зона; наверху доминирует богатая резиденция с разновысокими кровлями и более светлым декоративным камнем, на переднем плане — круглая оборонная башня. Именно это подтверждает proposed asymmetric real plan, но не навязывает показанное число этажей/башен/печей.

**Небольшая корректировка площадки:** оставить альтернативный visible front-right training envelope X−8..+18 / Y−31..−15 / Z0 м вместо более глубокого X−39..−10 / Y−30..−14. Новая площадка лучше читается от входа x36, находится вне центральной оси Y±12, рядом с правой часовней X−3..17/Y−55..−34 (зазор ≥3м), напротив караула +Y. Точный выбор между двумя площадками после terrain/collision и просмотра с нижней дороги, не строить обе автоматически. Правый сад остаётся за/сбоку, тихая зона. Добавить в последующий обмер `TrainingFrontRight`.

Новая резиденция в концепте заметно художественно богаче подготовленного Crown preview: арочные остеклённые галереи и окна, пиллястры и каменные наличники, акцентный центральный высокий павильон, скатная сланцевая крыша/медные детали, аккуратный шаг вертикалей и объёмные эркеры; не симметричный массив из solid boxes. Поэтому центральные шесть Keep мешей — **временное положение, габарит и силуэт**, не окончательное качество. Для финала отдельные новые рендерные/коллизионные модули: playable manor shell с окнами и дверями в геометрии, главный парадный зал, private living/servants и каменные лестницы, реальные крытые галереи/арки; высокая квадратная центральная часть плюс более низкие асимметричные крылья, круглый защитный ряд отдельно из проверенного Forgebox 18м. Уровень камня/цвета и архитектурное богатство проверять с нижнего входа и вблизи, не запекать фасад из картинки. Ворота, подъёмник, рельсы и галереи должны совпасть с фактической сеткой рельефа и маршрутами, не буквально с расположением в концепте.
## Actual candidate survey and first wall checkpoint, 29 Dec

Read-only candidate survey after verified wall save: 
`D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229/upper_manor_candidate_survey_v2.json`. All 19 parcel envelopes and 21 prepared meshes read back; no missing terrain probes. Original Crown assets' actual UE bounds agree with their source within 0.00161 cm. This confirms import identity, not suitability or traversability.

- **Ready for detailed manor authoring:** Donjon 117, Palace 192 and Cloister 36 probes all exactly the same flat summit terrain (Z=-0.00068m in C1 frame), zero non-Landscape top hits. Guardhouse X8..25/Y22..35 20 clear, Z approximately 0. Do not place old solid box cores as finished architecture.
- **Best first engineered upper civic terrace:** U1Left X45..60/Y12..43; floor -2.5m; 32 clear terrain probes, range -4.93..-0.03m; maximum 2.43m fill and 2.47m cut. Prefer separate supporting retaining/plinth structure and stepped edge, not bulk fill beyond surveyed rectangle.
- **Second viable terrace:** U2LeftLow X84..94/Y14..41 at -28m; 21 clear; terrain -31.43..-24.60; 3.43m fill, 3.40m cut. Maintain landing/vertical circulation and separate industrial left route.
- **Right-side first terrace:** U1Right X45..62/Y-48..-12; floor -2.5; 45 terrain probes, range -5.75..-0.04; fill 3.25m/cut 2.46m. One existing StreetSpline_Test2 top at X45/Y-48, Z0.01; do not overwrite; survey a trimmed edge or align the entry first.
- **Reject unengineered high left/right band:** U2LeftHigh needs 6.54m fill and 5.51m cut; U2RightHigh needs 5.47m fill, 3.49m cut; prefer regrade into narrower stepped ledges after detailed survey. U3RightHigh needs 3.14m fill/5.09m cut, U3RightLow 4.29m fill/3.26m cut; no blind flat platform.
- **Reject solid terrain on U3LeftIndustrialGallery:** 128 actual probes and 20.92m drop below proposed -26.5m deck (terrain -47.42..-35.44m). Use independently engineered arched support over industrial cavern with exact shaft/rail/lift interfaces, not the synthetic BaseTerrain slab.

### Candidate preexisting test obstruction (not the new accepted wall)

The actual candidate top survey hit an old `WallSpline_Test` actor across five proposed public/estate functions. It is not the verified new wall segment.
Forecourt 12 hits, X-4.4..9.8/Y-12..12, top Z28.8..52.4m; service 16 hits, X0.55..5.27/Y25..56; inner training 12 hits X-19.67..-10/Y-30..-18; alternate front-right training 15 hits X-8..5/Y-31..-15; chapel 8 hits X-3..2/Y-55..-34; garden 12 hits X-22.8..-18/Y-61..-34. StreetSpline_Test2 also crosses front-right training (3 hits) and forecourt edge (3 hits). Those are real conflicts, not an instruction to delete. Keep current 197 preexisting actors untouched until a specifically scoped candidate-only relocation/removal decision and expected affected actor snapshot. For now only manor/guardhouse/unobstructed civic parcels are suitable for planning.

### New architecture module brief (proposed; no assets or maps made)

Use C1 local metre coordinates, +X faces city entrance, +Y faces industrial/left. Actual flat envelopes permit a rich irregular palatial ensemble rather than old synthetic box cores. The following nested NEW module footprint limits are within surveyed clear manor parcels; dimensions are design caps, not blind placement or final art:
- Main great hall at X-99..-79/Y-26..26, floor 0; 20m depth, 52m span, facade/roof ridge approximately 37-41m. Distinct articulated entrances, real openings, large mullioned windows, dressed plinth, pilasters, reliefs, steep/sloped or tiered roof, independent floor modules for traversable volume. Avoid featureless box core.
- Central entrance pavilion X-80..-70/Y-10..10; articulate transition to hall rather than solid overlap. Aligned actual open doors on +X face, minimum clear horizontal 2.5m/height 3.5m for assembly test; interior staircase and headroom reserve, lower arch/vestibule, ornament as separate noncollision detail.
- Asymmetric north/industrial and south/garden wings within X-80..-49 and Y+30..+54 / Y-54..-30; deliberately vary depth, roof height (~27-33m), facade bay rhythms, bay roof and terraces. Leave central open courtyard approximately X-70..-49/Y-26..26. Avoid mirrored duplication; kitchen/service wing on +Y, reception/garden wing on -Y.
- Partial covered arcade connectors along X-76..-53, Y±27..32, maintain visible structural supports and usable 3m corridor instead of filled mass. Cloister or ceremonial outer door at X-55..-49/Y±13, actual open portal; separate internal gate, not fortress spline gate. Do not use existing 186/360-triangle solid Stone box cores as final.
- Build doors/opening jambs, arcades, stair flights/landings, columns/corbels, windows/glass, roof and floors as coherent modular shell, meaningful PBR stone/metal/weathered wood; collider split simple for flat walks/columns plus verified doorway/capsule paths, with noncollision decorative trim. Source/pivot in metric scale, cm export, no global scale correction. Actual near/wide views, footprint survey and doorway/floor support guard before candidate placement.
- Highest proposed manor ridge 40-41m should visibly crown verified wall tower peak 36.56m, without massive skyline dominance; 3-5m margin is composition test, not permission to increase overall heights arbitrarily.

### Verified first wall actual checkpoint

Saved candidate `Chernokorye_RebuildCandidate` SHA 7B86283B3CA30DB9884C0C0BF138EBDC1077076BA3B471B37F8244172DB5E6FC; backup BeforeWall_RailVerified.umap SHA FA653A732E9BE21EBC18AAFE29ED26D53A995CDCF373E8DC8575B5FF8B326EF4. New unique segment C1_Rebuild_WallSegment_01_18m only, no gate. 64.761099m, 18m nominal height, no main map change. Initial fresh generation still has one redundant last tread despite its 9 exact roof supports; do not describe as fixed initial spawn. One normal construction refresh followed by three stable verified normal states (0 redundant, 129 treads, 1 roof), independent readback same. All 72 deck points exact, 72 capsule supports max error 0.000138cm, 69 full-scene + 69 paired isolated +95/+100 sweeps. 197 original candidate actor classes/transforms/mesh/materials/instance counts exactly unchanged; only pointer addresses stripped from struct strings, no transform value ignored; 198 total. 136 protected package/config/profile hashes unchanged, exact editor preferences restored, both engine sessions EXIT0. Evidence wall_segment01_placement.json, wall_segment01_reload.json, wall_segment01_existing_actor_mesh_readback.json, wall_segment01_before_actor_mesh_snapshot.json, upper_manor_candidate_survey_v2.json in D checkpoint, exact original log Chernokorye_WallSegment01NormalRebuild.log and readback Chernokorye_WallSegment01Reload.log. No rendered screenshot from this NullRHI proof; root will capture during separately coordinated lookdev.

### Future candidate-only old sandbox obstruction removal policy (not executed)

Expected exact unique actor label WallSpline_Test, class /Game/HOE/Editor/Tools/BP_HOE_FortressWallSpline.BP_HOE_FortressWallSpline_C; location cm (-2314624.649844,-905270.736977,12229.139903), identity quaternion and unit scale; 924 StaticMeshComponents in 197-actor first-wall baseline. New verified 18m wall is a different class/tag/coordinate. Require explicit root editor handoff and actor-removal authorization, before-current-map SHA and independent recoverable backup, full actor/mesh snapshot before, correct map path only, exact unique actor class/label/world transform and component cardinality. If any identity differs, stop. Do not remove any source meshes or BP. Prefer exact candidate actor removal in editor transaction over temporary hide, because hidden geometry may still collide and interfere with capsule/placement. All other actors (including independent StreetSpline_Test2, rail, pilot street, verified wall) must retain exact class, transforms, static/instanced mesh refs, materials and counts; report old/after cardinality difference exactly one. Verify Undo/Redo restores/removes only this actor, normal saved readback, re-survey 19 parcel terrain unchanged and top blocking removed; save only candidate when authorized. Preserve original Chernokorye_CityBuilding and Province_West hashes and original external packages, all old source assets. Refuse hypothetical additional test actors: each needs own exact scoped approval. Root owns current editor; no removal executed.
