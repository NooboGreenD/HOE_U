#include "Craft/HoeCraftLibrary.h"
#include "Craft/HoeCraftCatalogAsset.h"
#include "Craft/HoeRawMaterials.h"
#include "Settings/HoeCombatSettings.h"

#include "UObject/SoftObjectPath.h"

namespace
{
	FHoeItemDef MakeCraftItem(
		const TCHAR* Id,
		const TCHAR* Name,
		EHoeCraftCategory Category,
		EHoeItemGrade Grade,
		int32 BrassCost,
		int32 VeinCost,
		int32 TaintGain,
		float DamageBonusPct,
		float RegenBonusPct,
		const TCHAR* MasterNote,
		const TCHAR* RequiredFaction = nullptr,
		int32 MinStep = 0)
	{
		FHoeItemDef D;
		D.Id = FName(Id);
		D.DisplayName = Name;
		D.Category = Category;
		D.Grade = Grade;
		D.BrassCost = BrassCost;
		D.VeinCost = VeinCost;
		D.TaintGain = TaintGain;
		D.DamageBonusPct = DamageBonusPct;
		D.RegenBonusPct = RegenBonusPct;
		D.bImplant = false;
		D.ImplantSlot = EHoeImplantSlot::None;
		D.VeinWeight = 0;
		D.RequiredFactionId = (RequiredFaction && *RequiredFaction) ? FName(RequiredFaction) : NAME_None;
		D.MinFactionStep = MinStep;
		D.MasterNote = MasterNote ? MasterNote : TEXT("");
		return D;
	}

	FHoeItemDef MakeImplantItem(
		const TCHAR* Id,
		const TCHAR* Name,
		EHoeImplantSlot Slot,
		EHoeItemGrade Grade,
		int32 BrassCost,
		int32 VeinCost,
		int32 TaintGain,
		float DamageBonusPct,
		float RegenBonusPct,
		int32 VeinWeight,
		const TCHAR* MasterNote)
	{
		FHoeItemDef D;
		D.Id = FName(Id);
		D.DisplayName = Name;
		D.Category = EHoeCraftCategory::Implants;
		D.Grade = Grade;
		D.BrassCost = BrassCost;
		D.VeinCost = VeinCost;
		D.TaintGain = TaintGain;
		D.DamageBonusPct = DamageBonusPct;
		D.RegenBonusPct = RegenBonusPct;
		D.bImplant = true;
		D.ImplantSlot = Slot;
		D.VeinWeight = VeinWeight;
		D.MasterNote = MasterNote ? MasterNote : TEXT("");
		return D;
	}

	FHoeItemDef MakeLegItem(const TCHAR* Id, const TCHAR* Name, EHoeItemGrade Grade, int32 BrassCost, int32 VeinCost, int32 TaintGain, int32 VeinWeight,
		float MovePct, float JumpPct, float CarryKg, float RegenPct, const TCHAR* MasterNote)
	{
		FHoeItemDef D = MakeImplantItem(Id, Name, EHoeImplantSlot::Legs, Grade, BrassCost, VeinCost, TaintGain, 0.0f, RegenPct, VeinWeight, MasterNote);
		D.MoveBonusPct = MovePct;
		D.JumpBonusPct = JumpPct;
		D.CarryBonus = CarryKg;
		return D;
	}

	TArray<FHoeItemDef> BuildDefaultCatalog()
	{
		TArray<FHoeItemDef> C;
		C.Reserve(72);

		// =========================================================================
		// 1. ЛАТУНЬ И ПАР (Parts — 8 предметов, #1..#8)
		// =========================================================================
		C.Add(MakeCraftItem(TEXT("BrassRivets"), TEXT("Заклёпка латунная"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Samovar, 2, 0, 0, 0.f, 0.f,
			TEXT("«Три удара молотком — и обшивка держит пар» — подмастерье Фома")));
		C.Add(MakeCraftItem(TEXT("BrassPlate"), TEXT("Латунный лист"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Samovar, 4, 0, 0, 0.f, 0.f,
			TEXT("Катаный прокат депо Бор-Пассажа, без ржи и раковин")));
		C.Add(MakeCraftItem(TEXT("ResonRod"), TEXT("Резонанс-стержень"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Skilled, 1, 1, 1, 0.f, 0.f,
			TEXT("Сердечник гудит в руке за минуту до Тревоги")));
		C.Add(MakeCraftItem(TEXT("SteamFitting"), TEXT("Паровой штуцер"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Samovar, 3, 0, 0, 0.f, 0.f,
			TEXT("Конусная резьба по стандарту Вечного Состава")));
		C.Add(MakeCraftItem(TEXT("BoilerValve"), TEXT("Клапан котла Ефима"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Skilled, 4, 1, 0, 0.f, 0.f,
			TEXT("Сбрасывает лишний пар прежде, чем сорвёт заклёпки")));
		C.Add(MakeCraftItem(TEXT("RailSpikes"), TEXT("Путевые костыли (связка)"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Samovar, 3, 0, 0, 0.f, 0.f,
			TEXT("Гранёная ковка для шпал узкоколейки Пепельного бора")));
		C.Add(MakeCraftItem(TEXT("CarSpring"), TEXT("Листовая рессора вагона"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Guild, 5, 1, 1, 0.f, 0.f,
			TEXT("Проложена промасленной жилой — гасит рывки на стыках")));
		C.Add(MakeCraftItem(TEXT("CouplerCore"), TEXT("Сердечник сцепки Состава"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Ligature, 6, 2, 1, 0.f, 0.f,
			TEXT("Держит три вагона на полном ходу сквозь Лес Осколков")));

		// =========================================================================
		// 2. ОРУЖИЕ БОРА (Weapons — 8 предметов, #9..#16; лучшее даёт бонус урона)
		// =========================================================================
		C.Add(MakeCraftItem(TEXT("WoodsmanCleaver"), TEXT("Колун смолокура"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Samovar, 3, 0, 0, 3.f, 0.f,
			TEXT("Тяжёлый обух для сучьев и одичалых гончих")));
		C.Add(MakeCraftItem(TEXT("TinkerPick"), TEXT("Клевец Жестянщика"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Skilled, 4, 1, 0, 5.f, 0.f,
			TEXT("Клюв пробивает костяной нарост и котловую жесть")));
		C.Add(MakeCraftItem(TEXT("ShardCutter"), TEXT("Резак Осколков"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Skilled, 3, 2, 1, 6.f, 0.f,
			TEXT("Кромка протравлена смолой — не вязнет в жиле")));
		C.Add(MakeCraftItem(TEXT("SleeperMaul"), TEXT("Шпальный молот артели"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Guild, 6, 1, 0, 7.f, 0.f,
			TEXT("Двуручный бой с латунным обручем на ударнике")));
		C.Add(MakeCraftItem(TEXT("SteamHatchet"), TEXT("Паровая секира вырубки"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Guild, 5, 2, 1, 8.f, 0.f,
			TEXT("Поршень в топорище досылает лезвие на замахе")));
		C.Add(MakeCraftItem(TEXT("PitchHook"), TEXT("Багор Капище-озера"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Guild, 4, 2, 1, 7.f, 2.f,
			TEXT("Баланс древка бережёт дыхание на долгой рубке")));
		C.Add(MakeCraftItem(TEXT("LigatureSabre"), TEXT("Лигатурный клинок Валта"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Ligature, 6, 3, 2, 10.f, 0.f,
			TEXT("Дол прошит живой нитью — поёт в унисон с пульсом (Жестянщики ≥13)"),
			TEXT("TinkersGuild"), 13));
		C.Add(MakeCraftItem(TEXT("SynodBroadsword"), TEXT("Печатный палаш Синода"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::SynodStamped, 8, 2, 0, 11.f, 0.f,
			TEXT("Клеймо трибунала на гарде: чистая сталь без Тлена (Синод ≥13)"),
			TEXT("LatunSynod"), 13));

		// =========================================================================
		// 3. ОСНАСТКА РЕЗОНАТОРА (Apparel — 8 предметов, #17..#24; лучшая даёт реген)
		// =========================================================================
		C.Add(MakeCraftItem(TEXT("PitchCloak"), TEXT("Смолёный плащ бора"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Samovar, 2, 1, 0, 0.f, 4.f,
			TEXT("Не пускает тёплый пепел за ворот на перегоне")));
		C.Add(MakeCraftItem(TEXT("StokerGauntlets"), TEXT("Краги кочегара"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Samovar, 3, 0, 0, 0.f, 3.f,
			TEXT("Ладони подбиты войлоком и медной сеткой")));
		C.Add(MakeCraftItem(TEXT("RivetPauldron"), TEXT("Наплечник с заклёпкой"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Skilled, 4, 0, 0, 0.f, 5.f,
			TEXT("Снимает отдачу при глухом блоке щитоносца")));
		C.Add(MakeCraftItem(TEXT("KilnMask"), TEXT("Маска-фильтр смолокурни"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Skilled, 3, 1, 0, 0.f, 6.f,
			TEXT("Угольный патрон выравнивает вдох в густом тумане")));
		C.Add(MakeCraftItem(TEXT("CarverBelt"), TEXT("Пояс резчика с ножнами"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Skilled, 2, 2, 1, 0.f, 7.f,
			TEXT("Крючья под инструмент и ампулы свежего среза")));
		C.Add(MakeCraftItem(TEXT("BrassRailCorset"), TEXT("Латунный корсет-рельс"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Guild, 5, 2, 1, 0.f, 9.f,
			TEXT("Держит осанку резонатора по чертежу Агры (docs/03 §4)")));
		C.Add(MakeCraftItem(TEXT("TrackWardenBrig"), TEXT("Бригантина путевого стража"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Ligature, 6, 2, 1, 2.f, 10.f,
			TEXT("Пластины подогнаны под бег по крышам вагонов (Состав ≥13)"),
			TEXT("EternalTrain"), 13));
		C.Add(MakeCraftItem(TEXT("SynodCuirass"), TEXT("Печатная кираса Синода"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::SynodStamped, 8, 3, 0, 0.f, 12.f,
			TEXT("Экранирует грудную клетку от дикого фона Шва (Синод ≥13)"),
			TEXT("LatunSynod"), 13));

		// =========================================================================
		// 4. РАСХОДНИКИ И ОБЕРЕГИ (Consumables — 8 предметов, #25..#32)
		// =========================================================================
		C.Add(MakeCraftItem(TEXT("SynodWard"), TEXT("Оберег-лицензия Синода"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Skilled, 3, 0, 0, 0.f, 0.f,
			TEXT("Жетон досмотра: патруль Синода не задаёт лишних вопросов")));
		C.Add(MakeCraftItem(TEXT("CleanVein"), TEXT("Жило-ткань очищенная"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Skilled, 0, 2, 1, 0.f, 0.f,
			TEXT("Промыта в рассоле — готова к хирургическому шву")));
		C.Add(MakeCraftItem(TEXT("VeinLantern"), TEXT("Жило-фонарь"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Guild, 1, 2, 1, 0.f, 5.f,
			TEXT("Тёплое янтарное свечение успокаивает сбитое дыхание")));
		C.Add(MakeCraftItem(TEXT("OkovyeSeal"), TEXT("Печать Оковья"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Guild, 2, 2, 1, 0.f, 0.f,
			TEXT("Восковой слепок с латунной нитью старого тракта")));
		C.Add(MakeCraftItem(TEXT("AgraBandage"), TEXT("Путевой бинт Агры"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Samovar, 1, 1, 0, 0.f, 2.f,
			TEXT("Чистая перевязка из сундука третьего вагона")));
		C.Add(MakeCraftItem(TEXT("ShardTorch"), TEXT("Смоляной факел Осколков"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Samovar, 2, 0, 0, 0.f, 0.f,
			TEXT("Горит ровно даже под сырым пеплом вырубки")));
		C.Add(MakeCraftItem(TEXT("CopperCandle"), TEXT("Свеча капеллана Меди"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Skilled, 2, 1, 0, 0.f, 3.f,
			TEXT("Медная стружка в воске трещит при приближении Яви")));
		C.Add(MakeCraftItem(TEXT("CryoVeinPhial"), TEXT("Капсула свежего среза (48 ч)"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Ligature, 3, 2, 1, 0.f, 0.f,
			TEXT("Держит жилу живой двое суток без холодильного вагона")));

		// =========================================================================
		// 5. УЗЛЫ СТАНЦИИ И РЕЛЬС (StationKit — 8 предметов, #33..#40)
		// =========================================================================
		C.Add(MakeCraftItem(TEXT("SemaphoreLens"), TEXT("Линза семафора Бор-Пассажа"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Skilled, 3, 1, 0, 0.f, 0.f,
			TEXT("Толстое янтарное стекло видно сквозь туман за версту")));
		C.Add(MakeCraftItem(TEXT("PlatformTongue"), TEXT("Язык станционного колокола"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Skilled, 4, 0, 0, 0.f, 0.f,
			TEXT("Отлит в размер перронного благовеста Тревоги")));
		C.Add(MakeCraftItem(TEXT("SwitchLock"), TEXT("Стрелочный замок колеи"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Samovar, 3, 0, 0, 0.f, 0.f,
			TEXT("Запирает переводной рельс от диверсий в бору")));
		C.Add(MakeCraftItem(TEXT("PeatBurner"), TEXT("Торфяная горелка депо"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Samovar, 2, 1, 0, 0.f, 0.f,
			TEXT("Греет масло стрелок в заморозки у озера")));
		C.Add(MakeCraftItem(TEXT("BarometerCoil"), TEXT("Мембрана барометра Дара"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Guild, 3, 2, 1, 0.f, 0.f,
			TEXT("Тонкая жильная плёнка для поста хода первого вагона")));
		C.Add(MakeCraftItem(TEXT("PitchCondenser"), TEXT("Змеевик смолокурни"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Guild, 5, 1, 0, 0.f, 0.f,
			TEXT("Медная трубка перегонки чистой живицы")));
		C.Add(MakeCraftItem(TEXT("TicketStamper"), TEXT("Пломбиратор кассы контрактов"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Guild, 4, 1, 0, 0.f, 0.f,
			TEXT("Ставит номерной оттиск артели на сданную ведомость")));
		C.Add(MakeCraftItem(TEXT("ShrineAnchor"), TEXT("Якорная скоба Капища"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Ligature, 5, 3, 2, 0.f, 0.f,
			TEXT("Вбивается в скалу у воды, чтобы Явь не снесла мостки")));

		// =========================================================================
		// 6. НЕЙРО-ИМПЛАНТЫ: 24 образца в исходном качестве. Остальные качества и притирку выводит HoeGearCatalog.cpp (docs/42 §7)
		// Слоты тела (docs/04 §5, D24): Глаза ×2, Уши ×2, Руки ×2, Сердце ×1, Позвоночник ×1, Ноги ×2
		// =========================================================================

		// --- Глаза (Eyes, макс. 2 слота): #41..#44 ---
		C.Add(MakeImplantItem(TEXT("ImplEyeAmber"), TEXT("Имплант: Янтарный зрачок"),
			EHoeImplantSlot::Eyes, EHoeItemGrade::Samovar, 2, 1, 2, 4.f, 2.f, 2,
			TEXT("Подсвечивает силуэт замаха в пепельной дымке")));
		C.Add(MakeImplantItem(TEXT("ImplEyeFog"), TEXT("Имплант: Мглистая линза"),
			EHoeImplantSlot::Eyes, EHoeItemGrade::Skilled, 2, 2, 3, 6.f, 0.f, 3,
			TEXT("Рассекает туман у Капище-озера, выявляя слабый шов брони")));
		C.Add(MakeImplantItem(TEXT("ImplEyeShard"), TEXT("Имплант: Осколочный прицел"),
			EHoeImplantSlot::Eyes, EHoeItemGrade::Ligature, 3, 3, 4, 9.f, -3.f, 4,
			TEXT("Острая фокусировка ценой рези в висках")));
		C.Add(MakeImplantItem(TEXT("ImplEyeSynod"), TEXT("Имплант: Печатное око Синода"),
			EHoeImplantSlot::Eyes, EHoeItemGrade::SynodStamped, 5, 2, 1, 5.f, 4.f, 2,
			TEXT("Сертифицированная оптика дознавателей")));

		// --- Уши (Ears, макс. 2 слота): #45..#48 ---
		C.Add(MakeImplantItem(TEXT("ImplEar"), TEXT("Имплант: Слух жил"),
			EHoeImplantSlot::Ears, EHoeItemGrade::Guild, 0, 3, 4, 4.f, 6.f, 3,
			TEXT("Слышит гул чужого удара раньше, чем дрогнет плечо")));
		C.Add(MakeImplantItem(TEXT("ImplEarBell"), TEXT("Имплант: Перепонка звонаря"),
			EHoeImplantSlot::Ears, EHoeItemGrade::Samovar, 2, 1, 2, 2.f, 7.f, 2,
			TEXT("Держит ровный ритм шага под перезвон семафора")));
		C.Add(MakeImplantItem(TEXT("ImplEarEcho"), TEXT("Имплант: Улитка Эха"),
			EHoeImplantSlot::Ears, EHoeItemGrade::Ligature, 2, 3, 4, 7.f, 4.f, 4,
			TEXT("Ловит шёпот Шва и возвращает его в точность контрудара")));
		C.Add(MakeImplantItem(TEXT("ImplEarValve"), TEXT("Имплант: Клапан тишины"),
			EHoeImplantSlot::Ears, EHoeItemGrade::Guild, 4, 1, 1, 0.f, 10.f, 2,
			TEXT("Отсекает вой пара — дыхание восстанавливается вдвое ровнее")));

		// --- Руки (Hands, макс. 2 слота): #49..#52 ---
		C.Add(MakeImplantItem(TEXT("ImplGrip"), TEXT("Имплант: Стальная хватка"),
			EHoeImplantSlot::Hands, EHoeItemGrade::Skilled, 2, 1, 2, 5.f, 0.f, 2,
			TEXT("Пальцы не разжимаются даже при пробитом блоке")));
		C.Add(MakeImplantItem(TEXT("ImplScar"), TEXT("Имплант: Шовный шрам"),
			EHoeImplantSlot::Hands, EHoeItemGrade::Guild, 0, 2, 3, 8.f, -5.f, 3,
			TEXT("Сырая жила вдоль предплечья: злой удар, тяжёлый откат")));
		C.Add(MakeImplantItem(TEXT("ImplHandPiston"), TEXT("Имплант: Латунное сухожилие"),
			EHoeImplantSlot::Hands, EHoeItemGrade::Guild, 3, 2, 2, 7.f, 2.f, 3,
			TEXT("Возвратная пружина Агры ускоряет смену стойки")));
		C.Add(MakeImplantItem(TEXT("ImplHandCleaver"), TEXT("Имплант: Кисть Жестянщика"),
			EHoeImplantSlot::Hands, EHoeItemGrade::Ligature, 5, 3, 3, 11.f, -3.f, 4,
			TEXT("Цеховой привод под тяжёлый обвес")));

		// --- Сердце (Heart, макс. 1 слот): #53..#56 ---
		C.Add(MakeImplantItem(TEXT("ImplLungs"), TEXT("Имплант: Мельничные лёгкие"),
			EHoeImplantSlot::Heart, EHoeItemGrade::Skilled, 1, 2, 2, 0.f, 10.f, 3,
			TEXT("Двойной клапан вдоха — стамина наливается на бегу")));
		C.Add(MakeImplantItem(TEXT("ImplHeartBellows"), TEXT("Имплант: Паровой мех"),
			EHoeImplantSlot::Heart, EHoeItemGrade::Guild, 3, 2, 2, 3.f, 12.f, 3,
			TEXT("Качает кровь ровно даже после трёх рывков подряд")));
		C.Add(MakeImplantItem(TEXT("ImplHeartFurnace"), TEXT("Имплант: Топка Ефима"),
			EHoeImplantSlot::Heart, EHoeItemGrade::Ligature, 4, 3, 3, 6.f, 9.f, 4,
			TEXT("Горячий пульс котельной артели в груди")));
		C.Add(MakeImplantItem(TEXT("ImplHeartArk"), TEXT("Имплант: Узел пульса Ковчега"),
			EHoeImplantSlot::Heart, EHoeItemGrade::SynodStamped, 6, 4, 5, 9.f, 14.f, 5,
			TEXT("Реликтовый контур первого поколения — тяжёлый, но мощный")));

		// --- Позвоночник (Spine, макс. 1 слот): #57..#60 ---
		C.Add(MakeImplantItem(TEXT("CoreFrame"), TEXT("Оправа Сердцевины"),
			EHoeImplantSlot::Spine, EHoeItemGrade::Ligature, 6, 3, 2, 10.f, 0.f, 4,
			TEXT("Несущая латунная шина вдоль хребта резонатора")));
		C.Add(MakeImplantItem(TEXT("ImplSpineRail"), TEXT("Имплант: Хребтовый рельс"),
			EHoeImplantSlot::Spine, EHoeItemGrade::Skilled, 3, 1, 1, 4.f, 6.f, 2,
			TEXT("Разгружает спину и гасит инерцию замаха")));
		C.Add(MakeImplantItem(TEXT("ImplSpineBuffer"), TEXT("Имплант: Демпфер Меди"),
			EHoeImplantSlot::Spine, EHoeItemGrade::Guild, 3, 2, 1, 2.f, 8.f, 1,
			TEXT("Почти невесомый буфер капеллана — минимум нагрузки на жилу")));
		C.Add(MakeImplantItem(TEXT("ImplSpineSeam"), TEXT("Имплант: Шовный проводник"),
			EHoeImplantSlot::Spine, EHoeItemGrade::SynodStamped, 5, 4, 5, 12.f, -6.f, 5,
			TEXT("Прямой мост к резонансу Шва: предельная мощь на грани Тлена")));

		// --- Ноги (Legs, макс. 2 слота) ---
		C.Add(MakeLegItem(TEXT("ImplLegQuiet"), TEXT("Имплант: Костяная голень Резчика"),
			EHoeItemGrade::Samovar, 1, 1, 2, 2, 2.f, 5.f, 0.f, 3.f,
			TEXT("Кость чужая, жила своя. По Шву ступает без стука")));
		C.Add(MakeLegItem(TEXT("ImplLegSpring"), TEXT("Имплант: Рессорная стопа"),
			EHoeItemGrade::Skilled, 3, 1, 1, 2, 2.5f, 15.f, 0.f, 0.f,
			TEXT("Лист вагонной рессоры вместо стопы. Артель прыгает с крыши на крышу")));
		C.Add(MakeLegItem(TEXT("ImplLegPiston"), TEXT("Имплант: Поршневая нога Державы"),
			EHoeItemGrade::Guild, 4, 2, 2, 3, 0.f, 4.f, 5.f, 0.f,
			TEXT("Сама несёт броню. Хозяин несёт только ногу")));
		C.Add(MakeLegItem(TEXT("ImplLegStrut"), TEXT("Имплант: Опора паломника"),
			EHoeItemGrade::Ligature, 5, 2, 2, 3, 4.f, 8.f, 2.f, 4.f,
			TEXT("Латунная ферма от бедра до земли. Синод ведёт счёт её шагам")));

		// =========================================================================
		// 7. ИЗДЕЛИЯ ИЗ СЫРЬЯ ПРОВИНЦИЙ (docs/41 §6.10): за полным набором надо объехать запад
		// =========================================================================
		const auto AddFromRaw = [&C](FHoeItemDef Def, TMap<FName, int32> RawCost)
		{
			Def.RawCost = MoveTemp(RawCost);
			C.Add(MoveTemp(Def));
		};
		AddFromRaw(MakeCraftItem(TEXT("TarredSleeper"), TEXT("Смолёная шпала"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Samovar, 0, 0, 0, 0.f, 0.f,
			TEXT("Бор держит рельс сам: своим деревом и своей смолой")),
			{ { "LarchLog", 2 }, { "LarchResin", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("HillSteel"), TEXT("Горная сталь"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Skilled, 1, 0, 0, 0.f, 0.f,
			TEXT("Три меры руды, две угля, остальное терпение")),
			{ { "AditOre", 3 }, { "PitCoal", 2 } });
		AddFromRaw(MakeCraftItem(TEXT("OakRib"), TEXT("Дубовый шпангоут"),
			EHoeCraftCategory::Parts, EHoeItemGrade::Skilled, 2, 0, 0, 0.f, 0.f,
			TEXT("Гнут паром на верфи Лиловой Прибрежи, пока дуб сырой")),
			{ { "YardOak", 3 }, { "LarchResin", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("HillPick"), TEXT("Кайло горняка"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Skilled, 1, 0, 0, 6.f, 0.f,
			TEXT("Клюв горной стали, черенок из дуба")),
			{ { "AditOre", 3 }, { "PitCoal", 2 }, { "YardOak", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("DeadOreBlade"), TEXT("Клинок мёртвой руды"),
			EHoeCraftCategory::Weapons, EHoeItemGrade::Guild, 3, 0, 0, 9.f, 0.f,
			TEXT("Сталь Каймы дюн не принимает Тлен и не поёт в Явь")),
			{ { "DeadOre", 4 }, { "PitCoal", 2 } });
		AddFromRaw(MakeCraftItem(TEXT("ShepherdCloak"), TEXT("Войлочный плащ пастуха"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Skilled, 0, 0, 0, 0.f, 7.f,
			TEXT("Валяют в Засевье, смолят в бору: ветер остаётся снаружи")),
			{ { "Wool", 4 }, { "LarchResin", 2 } });
		AddFromRaw(MakeCraftItem(TEXT("SporeMask"), TEXT("Маска с ядром-спорой"),
			EHoeCraftCategory::Apparel, EHoeItemGrade::Guild, 2, 0, 1, 0.f, 10.f,
			TEXT("Ядро дышит вместе с вами, уголь держит пыльцу")),
			{ { "SporeCore", 2 }, { "PitCoal", 2 }, { "Wool", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("PilgrimBedroll"), TEXT("Тюфяк паломника"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Samovar, 0, 0, 0, 0.f, 3.f,
			TEXT("Сено Угольного Края и шерсть Засевья: сон в дороге")),
			{ { "MeadowHay", 4 }, { "Wool", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("SaltedFish"), TEXT("Бочонок солёной рыбы"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Samovar, 0, 0, 0, 0.f, 4.f,
			TEXT("Соль делает из скоропорта товар на всю дорогу")),
			{ { "Fish", 3 }, { "SeaSalt", 2 } });
		AddFromRaw(MakeCraftItem(TEXT("HeatherMead"), TEXT("Вересковая медовуха"),
			EHoeCraftCategory::Consumables, EHoeItemGrade::Skilled, 0, 0, 0, 0.f, 6.f,
			TEXT("Бочка дубовая, мёд горький, дыхание ровное")),
			{ { "HeatherHoney", 2 }, { "YardOak", 1 } });
		AddFromRaw(MakeCraftItem(TEXT("LiveOreLamp"), TEXT("Лампа живой руды"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Skilled, 2, 0, 1, 0.f, 0.f,
			TEXT("Светит сама, пока руда тёплая; вешают у стрелок")),
			{ { "LiveOre", 3 }, { "LarchResin", 1 } });
		// Чертёж Жестянщиков (docs/22 §3.6): собирают у смотрителя на ярусе мачты, docs/44.
		AddFromRaw(MakeCraftItem(TEXT("FlyerKit"), TEXT("Набор лёгкого жилолёта"),
			EHoeCraftCategory::StationKit, EHoeItemGrade::Ligature, 8, 4, 2, 0.f, 0.f,
			TEXT("Четыре клетки, холст и винт. Остальное смелость"), TEXT("TinkersGuild"), 17),
			{ { "LiveLigature", 2 }, { "WaxedCloth", 4 }, { "OakRib", 3 }, { "HillSteel", 2 }, { "BrassPlate", 4 }, { "FishGlue", 2 } });
		return C;
	}
}

const TArray<FHoeItemDef>& FHoeCraftLibrary::GetDefaultCatalog()
{
	static const TArray<FHoeItemDef> DefaultCatalog = []()
	{
		TArray<FHoeItemDef> Catalog = BuildDefaultCatalog();
		AddGearCatalog(Catalog);
		return Catalog;
	}();
	return DefaultCatalog;
}

const TArray<FHoeItemDef>& FHoeCraftLibrary::GetAll()
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	if (!S.CraftCatalogAsset.IsNull())
	{
		UHoeCraftCatalogAsset* Loaded = S.CraftCatalogAsset.Get();
		if (!Loaded)
		{
			static FSoftObjectPath LastFailedPath;
			const FSoftObjectPath DesiredPath = S.CraftCatalogAsset.ToSoftObjectPath();
			if (DesiredPath != LastFailedPath)
			{
				Loaded = S.CraftCatalogAsset.LoadSynchronous();
				if (!Loaded)
				{
					LastFailedPath = DesiredPath;
				}
			}
		}

		if (Loaded && Loaded->Recipes.Num() > 0)
		{
			return Loaded->Recipes;
		}
	}

	return GetDefaultCatalog();
}

const FHoeItemDef* FHoeCraftLibrary::Find(FName Id)
{
	if (Id.IsNone())
	{
		return nullptr;
	}

	const TArray<FHoeItemDef>& All = GetAll();
	if (&All == &GetDefaultCatalog())
	{
		static const TMap<FName, int32> IndexById = []()
		{
			TMap<FName, int32> Map;
			for (const FHoeItemDef& Item : GetDefaultCatalog())
			{
				Map.Add(Item.Id, Map.Num());
			}
			return Map;
		}();
		const int32* Index = IndexById.Find(Id);
		return Index ? &All[*Index] : nullptr;
	}
	return All.FindByPredicate([Id](const FHoeItemDef& Item) { return Item.Id == Id; });
}

bool FHoeItemDef::FitsPlace(EHoeGearPlace Place) const
{
	switch (Place)
	{
		case EHoeGearPlace::Weapon:
		case EHoeGearPlace::SpareWeapon: return IsWeapon() && WeaponKind != EHoeWeaponKind::Shield;
		case EHoeGearPlace::Shield:      return WeaponKind == EHoeWeaponKind::Shield;
		default:                         return IsArmour() && ArmourPlace == Place;
	}
}

FString FHoeCraftLibrary::GetItemName(FName Id)
{
	if (Id == BrassId())
	{
		return TEXT("Латунный лом");
	}
	if (Id == VeinId())
	{
		return TEXT("Живая жила");
	}
	if (const FHoeRawMaterial* Raw = FHoeRawMaterials::Find(Id))
	{
		return Raw->Name;
	}
	const FHoeItemDef* Def = Find(Id);
	return Def ? Def->DisplayName : Id.ToString();
}

FString FHoeCraftLibrary::GetFullName(const FHoeItemDef& Def)
{
	return Def.IsGear() || Def.bImplant ? FString::Printf(TEXT("%s, %s"), *Def.DisplayName, GetQualityName(Def)) : Def.DisplayName;
}

FName FHoeCraftLibrary::MakeGradeId(FName Pattern, EHoeItemGrade Grade)
{
	// Без «_1» на конце: FName прочёл бы это как номер.
	static const TCHAR* Suffixes[GradeCount] = { TEXT("Common"), TEXT("Uncommon"), TEXT("Rare"), TEXT("Epic"), TEXT("Legendary") };
	return FName(*FString::Printf(TEXT("%s-%s"), *Pattern.ToString(), Suffixes[static_cast<int32>(Grade)]));
}

const FHoeItemDef* FHoeCraftLibrary::FindGrade(FName Pattern, EHoeItemGrade Grade)
{
	if (const FHoeItemDef* Def = Find(MakeGradeId(Pattern, Grade)))
	{
		return Def;
	}
	// Имплант своего исходного качества сохранил старый код без приставки: он лежит в сохранениях игроков.
	const FHoeItemDef* Def = Find(Pattern);
	return Def && Def->Grade == Grade ? Def : nullptr;
}

const FHoeItemDef* FHoeCraftLibrary::GetUpgrade(const FHoeItemDef& Def)
{
	if (!Def.bImplant || Def.Pattern.IsNone())
	{
		return nullptr;
	}
	if (Def.Fit < MaxFit)
	{
		const FHoeItemDef* Fresh = FindGrade(Def.Pattern, Def.Grade);
		return Fresh ? Find(FName(*FString::Printf(TEXT("%s+%d"), *Fresh->Id.ToString(), Def.Fit + 1))) : nullptr;
	}
	const int32 Next = static_cast<int32>(Def.Grade) + 1;
	return Next < GradeCount ? FindGrade(Def.Pattern, static_cast<EHoeItemGrade>(Next)) : nullptr;
}

TMap<FName, int32> FHoeCraftLibrary::GetUpgradeCost(const FHoeItemDef& Def, const FHoeItemDef& Next)
{
	TMap<FName, int32> Cost;
	const int32 Grade = static_cast<int32>(Def.Grade);
	if (Next.Grade == Def.Grade)
	{
		Cost.Add(BrassId(), (Grade + 1) * Next.Fit);
		Cost.Add("LiveOre", Next.Fit + Grade / 2);
		if (Next.Fit == MaxFit)
		{
			Cost.Add(Grade >= 2 ? FName("LiveLigature") : FName("FishGlue"), 1);
		}
		return Cost;
	}
	// Переборка в следующее качество: половина новой работы, корпус уже есть.
	const auto AddHalf = [&Cost](FName Id, int32 Count)
	{
		if (Count > 0)
		{
			Cost.Add(Id, FMath::DivideAndRoundUp(Count, 2));
		}
	};
	AddHalf(BrassId(), Next.BrassCost);
	AddHalf(VeinId(), Next.VeinCost);
	for (const TPair<FName, int32>& Raw : Next.RawCost)
	{
		AddHalf(Raw.Key, Raw.Value);
	}
	return Cost;
}

int32 FHoeCraftLibrary::GetGradeCraftTier(EHoeItemGrade Grade)
{
	static constexpr int32 Tiers[GradeCount] = { 0, 10, 30, 55, 80 };
	return Tiers[static_cast<int32>(Grade)];
}

int32 FHoeCraftLibrary::GetGradeTeachCap(EHoeItemGrade Grade)
{
	static constexpr int32 Caps[GradeCount] = { 20, 40, 65, 90, 100 };
	return Caps[static_cast<int32>(Grade)];
}

const TCHAR* FHoeCraftLibrary::GetQualityName(const FHoeItemDef& Def)
{
	return Def.bUnique ? TEXT("уникальное") : GetQualityName(Def.Grade);
}

const TCHAR* FHoeCraftLibrary::GetQualityName(EHoeItemGrade Grade)
{
	static const TCHAR* Names[GradeCount] = { TEXT("обычное"), TEXT("необычное"), TEXT("редкое"), TEXT("эпическое"), TEXT("легендарное") };
	return Names[static_cast<int32>(Grade)];
}

const TCHAR* FHoeCraftLibrary::GetWeaponKindName(EHoeWeaponKind Kind)
{
	switch (Kind)
	{
		case EHoeWeaponKind::Sword:      return TEXT("Меч");
		case EHoeWeaponKind::Blade:      return TEXT("Клинок");
		case EHoeWeaponKind::TwoHanded:  return TEXT("Двуручное");
		case EHoeWeaponKind::Polearm:    return TEXT("Древковое");
		case EHoeWeaponKind::Staff:      return TEXT("Посох");
		case EHoeWeaponKind::Shield:     return TEXT("Щит");
		case EHoeWeaponKind::SteamRifle: return TEXT("Пар-винтовка");
		default:                         return TEXT("—");
	}
}

const TCHAR* FHoeCraftLibrary::GetArmourClassName(EHoeArmourClass Class)
{
	switch (Class)
	{
		case EHoeArmourClass::Light:  return TEXT("Лёгкий доспех");
		case EHoeArmourClass::Medium: return TEXT("Средний доспех");
		case EHoeArmourClass::Heavy:  return TEXT("Тяжёлый доспех");
		default:                      return TEXT("—");
	}
}

const TCHAR* FHoeCraftLibrary::GetPlaceName(EHoeGearPlace Place)
{
	switch (Place)
	{
		case EHoeGearPlace::Weapon:      return TEXT("Оружие");
		case EHoeGearPlace::SpareWeapon: return TEXT("Запасное");
		case EHoeGearPlace::Shield:      return TEXT("Щит");
		case EHoeGearPlace::Head:        return TEXT("Голова");
		case EHoeGearPlace::Chest:       return TEXT("Торс");
		case EHoeGearPlace::Hands:       return TEXT("Руки");
		case EHoeGearPlace::Legs:        return TEXT("Ноги");
		default:                         return TEXT("—");
	}
}

const TCHAR* FHoeCraftLibrary::GetTraitText(EHoeGearTrait Trait)
{
	switch (Trait)
	{
		case EHoeGearTrait::ThirdShot:  return TEXT("В каморе три патрона вместо двух.");
		case EHoeGearTrait::SteamFrame: return TEXT("Котёл за спиной несёт доспех сам: вес не замедляет.");
		case EHoeGearTrait::LiveSeam:   return TEXT("Каждый удар по живому возвращает 3 здоровья.");
		case EHoeGearTrait::TaintEdge:  return TEXT("Плюс 1% урона за каждые 4 единицы вашего Тлена.");
		case EHoeGearTrait::Breaker:    return TEXT("Тяжёлый удар сильнее на 25%.");
		case EHoeGearTrait::ArkVoice:   return TEXT("Волна посоха бьёт в полтора раза дальше.");
		case EHoeGearTrait::CarDoor:    return TEXT("Блок щитом тратит вдвое меньше стамины.");
		default:                        return TEXT("");
	}
}

void FHoeCraftLibrary::GetRecipesByCategory(EHoeCraftCategory Category, TArray<const FHoeItemDef*>& OutRecipes, bool bWithFitted)
{
	OutRecipes.Reset();
	for (const FHoeItemDef& Item : GetAll())
	{
		if (Item.Category == Category && (Item.Fit == 0 || bWithFitted))
		{
			OutRecipes.Add(&Item);
		}
	}
}

const TCHAR* FHoeCraftLibrary::GetCategoryName(EHoeCraftCategory Category)
{
	switch (Category)
	{
		case EHoeCraftCategory::Parts:       return TEXT("Латунь и пар");
		case EHoeCraftCategory::Weapons:     return TEXT("Оружие");
		case EHoeCraftCategory::Apparel:     return TEXT("Доспехи и одежда");
		case EHoeCraftCategory::Consumables: return TEXT("Расходники и обереги");
		case EHoeCraftCategory::StationKit:  return TEXT("Узлы станции и рельс");
		case EHoeCraftCategory::Implants:    return TEXT("Импланты");
		default:                             return TEXT("Прочее");
	}
}

const TCHAR* FHoeCraftLibrary::GetSlotName(EHoeImplantSlot Slot)
{
	switch (Slot)
	{
		case EHoeImplantSlot::Eyes:  return TEXT("Глаза");
		case EHoeImplantSlot::Ears:  return TEXT("Уши");
		case EHoeImplantSlot::Hands: return TEXT("Руки");
		case EHoeImplantSlot::Heart: return TEXT("Сердце");
		case EHoeImplantSlot::Spine: return TEXT("Позвоночник");
		case EHoeImplantSlot::Legs:  return TEXT("Ноги");
		default:                     return TEXT("—");
	}
}

int32 FHoeCraftLibrary::GetSlotMaxCount(EHoeImplantSlot Slot)
{
	switch (Slot)
	{
		case EHoeImplantSlot::Eyes:  return 2;
		case EHoeImplantSlot::Ears:  return 2;
		case EHoeImplantSlot::Hands: return 2;
		case EHoeImplantSlot::Heart: return 1;
		case EHoeImplantSlot::Spine: return 1;
		case EHoeImplantSlot::Legs:  return 2;
		default:                     return 0;
	}
}

EHoeImplantSlot FHoeCraftLibrary::GetSocketSlot(int32 Socket)
{
	using S = EHoeImplantSlot;
	static constexpr S Sockets[TotalBodySlots] = { S::Eyes, S::Eyes, S::Ears, S::Ears, S::Hands, S::Hands, S::Heart, S::Spine, S::Legs, S::Legs };
	return Socket >= 0 && Socket < TotalBodySlots ? Sockets[Socket] : S::None;
}

const TCHAR* FHoeCraftLibrary::GetGradeName(EHoeItemGrade Grade)
{
	switch (Grade)
	{
		case EHoeItemGrade::Samovar:      return TEXT("Самовар");
		case EHoeItemGrade::Skilled:      return TEXT("Опытный");
		case EHoeItemGrade::Guild:        return TEXT("Цеховой");
		case EHoeItemGrade::Ligature:     return TEXT("Лигатурный");
		case EHoeItemGrade::SynodStamped: return TEXT("Печатный");
		default:                          return TEXT("—");
	}
}
