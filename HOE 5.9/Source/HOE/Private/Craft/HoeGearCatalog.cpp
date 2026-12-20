#include "Craft/HoeCraftLibrary.h"

#include "Algo/Find.h"

/**
 * Детали из сырья, образцы оружия и доспехов семи фракций и уникальные вещи (docs/42).
 * Образец описан один раз, пять качеств выводятся из него правилами ниже.
 */
namespace HoeGearCatalog
{
	using FCost = TMap<FName, int32>;

	/** Заготовка, которая нужна сверх металла и сукна. */
	enum class EExtra : uint8 { None, Haft, Stock, Rod, Rivets, Valve };

	struct FGearPattern
	{
		const TCHAR* Id;
		const TCHAR* Name;
		EHoeWeaponKind Kind;
		EHoeArmourClass Class;
		EHoeGearPlace Place;
		const TCHAR* Faction;
		EExtra Extra;
		const TCHAR* Note;
	};

	constexpr const TCHAR* Synod = TEXT("LatunSynod");
	constexpr const TCHAR* Tinkers = TEXT("TinkersGuild");
	constexpr const TCHAR* Train = TEXT("EternalTrain");
	constexpr const TCHAR* Empire = TEXT("WheelEmpire");
	constexpr const TCHAR* Carvers = TEXT("Carvers");
	constexpr const TCHAR* Barons = TEXT("FreeBaronies");
	constexpr const TCHAR* Echo = TEXT("EchoBrethren");

	using K = EHoeWeaponKind;
	using A = EHoeArmourClass;
	using P = EHoeGearPlace;
	using X = EExtra;

	const FGearPattern Patterns[] = {
		// --- Оружие ---
		{ TEXT("SynodSword"), TEXT("Палаш Синода"), K::Sword, A::None, P::Weapon, Synod, X::Rivets,
			TEXT("Прямой клинок досмотра. Гарда отлита одиннадцатью зубцами Печати.") },
		{ TEXT("BaronSabre"), TEXT("Сабля Дикобережья"), K::Sword, A::None, P::Weapon, Barons, X::Rivets,
			TEXT("Кривая, чтобы рубить снасти, и короткая, чтобы не цеплять борт.") },
		{ TEXT("CarverKnife"), TEXT("Срезной нож Резчиков"), K::Blade, A::None, P::Weapon, Carvers, X::Rivets,
			TEXT("Им вскрывают жилу, пока она спит. Будить не советуют.") },
		{ TEXT("ResonatorBlade"), TEXT("Клинок-резонатор"), K::Blade, A::None, P::Weapon, Tinkers, X::Rod,
			TEXT("Инструмент по жилам, ставший оружием. В Явь он бьёт сам.") },
		{ TEXT("TrackMaul"), TEXT("Путевой молот артели"), K::TwoHanded, A::None, P::Weapon, Train, X::Haft,
			TEXT("Забивает костыль с двух ударов. Остальное с одного.") },
		{ TEXT("BaronAxe"), TEXT("Баронский колун"), K::TwoHanded, A::None, P::Weapon, Barons, X::Haft,
			TEXT("Клеймо на обухе говорит, чей лес. Лезвие говорит то же самое.") },
		{ TEXT("EmpirePike"), TEXT("Пика Державы"), K::Polearm, A::None, P::Weapon, Empire, X::Haft,
			TEXT("Пехота Державы держит ею линию, пока подходят паровые панцири.") },
		{ TEXT("EchoStaff"), TEXT("Посох-камертон братства"), K::Staff, A::None, P::Weapon, Echo, X::Rod,
			TEXT("Не колдовство: вилка камертона и жила в древке. Ударь, и ответит всё, что слышит.") },
		{ TEXT("ChaplainStaff"), TEXT("Посох капеллана"), K::Staff, A::None, P::Weapon, Synod, X::Rod,
			TEXT("Медный колокол на древке. Паства слышит молитву, твари слышат удар.") },
		{ TEXT("BoilerShield"), TEXT("Котловой щит"), K::Shield, A::None, P::Shield, Train, X::Rivets,
			TEXT("Вырезан из списанного котла. Вмятины оставлены нарочно.") },
		{ TEXT("WheelShield"), TEXT("Щит-колесо Державы"), K::Shield, A::None, P::Shield, Empire, X::Rivets,
			TEXT("Восемь спиц, один обод, ни шага назад.") },
		{ TEXT("SynodRifle"), TEXT("Пар-винтовка Синода"), K::SteamRifle, A::None, P::Weapon, Synod, X::Stock,
			TEXT("Два выстрела на бой. Третий Синод считает гордыней.") },
		{ TEXT("EmpireRifle"), TEXT("Линейный штуцер Державы"), K::SteamRifle, A::None, P::Weapon, Empire, X::Stock,
			TEXT("Собран в Валте, пристрелян на насыпи.") },

		// --- Лёгкие доспехи ---
		{ TEXT("CarverHood"), TEXT("Капюшон Резчика"), K::None, A::Light, P::Head, Carvers, X::None, TEXT("Лоскуты с чужих курток. Имён на подкладке лучше не читать.") },
		{ TEXT("CarverJacket"), TEXT("Латаная куртка Резчика"), K::None, A::Light, P::Chest, Carvers, X::None, TEXT("Двенадцать карманов, четыре из них знает таможня.") },
		{ TEXT("CarverWraps"), TEXT("Обмотки Резчика"), K::None, A::Light, P::Hands, Carvers, X::None, TEXT("Пальцы открыты: жилу режут на ощупь.") },
		{ TEXT("CarverBoots"), TEXT("Тихие сапоги Резчика"), K::None, A::Light, P::Legs, Carvers, X::None, TEXT("Подошва из войлока. Шов не любит стука.") },
		{ TEXT("EchoMask"), TEXT("Маска братства"), K::None, A::Light, P::Head, Echo, X::None, TEXT("Без прорези рта: говорит не тот, кто носит.") },
		{ TEXT("EchoRobe"), TEXT("Ряса Эхо-братства"), K::None, A::Light, P::Chest, Echo, X::None, TEXT("Сукно гудит на ветру одной и той же нотой.") },
		{ TEXT("EchoSleeves"), TEXT("Нарукавья братства"), K::None, A::Light, P::Hands, Echo, X::None, TEXT("Шнуры завязаны по числу услышанных голосов.") },
		{ TEXT("EchoSkirt"), TEXT("Полы и онучи братства"), K::None, A::Light, P::Legs, Echo, X::None, TEXT("По грибным низинам ходят босиком или в этом.") },

		// --- Средние доспехи ---
		{ TEXT("TinkerGoggles"), TEXT("Окуляры Жестянщика"), K::None, A::Medium, P::Head, Tinkers, X::Rivets, TEXT("Три линзы: для шва, для шестерни и для вранья заказчика.") },
		{ TEXT("TinkerApron"), TEXT("Фартук-нагрудник Жестянщика"), K::None, A::Medium, P::Chest, Tinkers, X::Rivets, TEXT("Вощёный холст, под ним латунь. Отмывается от всего, кроме долгов.") },
		{ TEXT("TinkerGloves"), TEXT("Краги Жестянщика"), K::None, A::Medium, P::Hands, Tinkers, X::Rivets, TEXT("Держат раскалённую заклёпку и холодную руку.") },
		{ TEXT("TinkerGreaves"), TEXT("Наколенники Жестянщика"), K::None, A::Medium, P::Legs, Tinkers, X::Rivets, TEXT("Половину работы делают на коленях, и это не молитва.") },
		{ TEXT("TrackCap"), TEXT("Каска путевого стража"), K::None, A::Medium, P::Head, Train, X::Rivets, TEXT("Спереди знак артели: колокол в петле.") },
		{ TEXT("TrackBrigandine"), TEXT("Бригантина артели"), K::None, A::Medium, P::Chest, Train, X::Rivets, TEXT("Пластины под сукном, чтобы не звенеть на крыше вагона.") },
		{ TEXT("TrackGauntlets"), TEXT("Рукавицы сцепщика"), K::None, A::Medium, P::Hands, Train, X::Rivets, TEXT("Пальцев у сцепщика десять, и он намерен так и оставить.") },
		{ TEXT("TrackBoots"), TEXT("Подкованные сапоги артели"), K::None, A::Medium, P::Legs, Train, X::Rivets, TEXT("Подковы под шаг шпал.") },

		// --- Тяжёлые доспехи ---
		{ TEXT("EmpireHelm"), TEXT("Шлем парового панциря"), K::None, A::Heavy, P::Head, Empire, X::Valve, TEXT("Смотровая щель узкая: впереди всё равно только приказ.") },
		{ TEXT("EmpireCuirass"), TEXT("Кираса парового панциря"), K::None, A::Heavy, P::Chest, Empire, X::Valve, TEXT("Клёпаная сталь с колесом на груди. Надевают вдвоём.") },
		{ TEXT("EmpireGauntlets"), TEXT("Латные рукавицы Державы"), K::None, A::Heavy, P::Hands, Empire, X::Rivets, TEXT("Честь отдают глухим звоном.") },
		{ TEXT("EmpireGreaves"), TEXT("Поножи парового панциря"), K::None, A::Heavy, P::Legs, Empire, X::Rivets, TEXT("Медленно, зато насыпь остаётся за вами.") },
		{ TEXT("SynodHelm"), TEXT("Шлем дознавателя"), K::None, A::Heavy, P::Head, Synod, X::Rivets, TEXT("На лбу сомкнутое око. Открывать не пробовали.") },
		{ TEXT("SynodPlate"), TEXT("Панцирь дознавателя"), K::None, A::Heavy, P::Chest, Synod, X::Rivets, TEXT("Чёрный шёлк поверх латуни: сначала видят шёлк.") },
		{ TEXT("SynodGauntlets"), TEXT("Перчатки дознавателя"), K::None, A::Heavy, P::Hands, Synod, X::Rivets, TEXT("На ладони оттиск Печати, чтобы подпись не подделали.") },
		{ TEXT("SynodGreaves"), TEXT("Поножи дознавателя"), K::None, A::Heavy, P::Legs, Synod, X::Rivets, TEXT("Следы от них узнают и без подписи.") },
	};

	struct FUnique
	{
		const TCHAR* Id;
		const TCHAR* Name;
		const TCHAR* Pattern;
		EHoeGearTrait Trait;
		/** Деталь, в которой вся суть: своя у каждой вещи. */
		const TCHAR* Heart;
		const TCHAR* Note;
	};

	const FUnique Uniques[] = {
		{ TEXT("EleventhCog"), TEXT("Пар-винтовка «Одиннадцатый зубец»"), TEXT("SynodRifle"), EHoeGearTrait::ThirdShot, TEXT("SemaphoreLens"),
			TEXT("Последний зубец Печати, перелитый в затвор. Третий выстрел прощают только ей.") },
		{ TEXT("IronColonel"), TEXT("Панцирь «Чугунный полковник»"), TEXT("EmpireCuirass"), EHoeGearTrait::SteamFrame, TEXT("CouplerCore"),
			TEXT("Первый паровой панцирь Державы. Полковник из строя вышел, панцирь остался.") },
		{ TEXT("AgrasStitch"), TEXT("Клинок «Шов Агры»"), TEXT("ResonatorBlade"), EHoeGearTrait::LiveSeam, TEXT("CryoVeinPhial"),
			TEXT("Агра резала им живых, чтобы они жили дальше. Клинок привык.") },
		{ TEXT("BorrowedBone"), TEXT("Нож «Чужая кость»"), TEXT("CarverKnife"), EHoeGearTrait::TaintEdge, TEXT("ShrineAnchor"),
			TEXT("Чем меньше в вас вас, тем он острее.") },
		{ TEXT("WildcoastToll"), TEXT("Колун «Береговая пошлина»"), TEXT("BaronAxe"), EHoeGearTrait::Breaker, TEXT("OakRib"),
			TEXT("Платили им всегда один раз.") },
		{ TEXT("ArkVoiceStaff"), TEXT("Посох «Голос Ковчега»"), TEXT("EchoStaff"), EHoeGearTrait::ArkVoice, TEXT("BarometerCoil"),
			TEXT("Камертон из обшивки Ковчега. Нота, на которой мир треснул.") },
		{ TEXT("FirstCarDoor"), TEXT("Щит «Дверь первого вагона»"), TEXT("BoilerShield"), EHoeGearTrait::CarDoor, TEXT("CarSpring"),
			TEXT("Та самая дверь. С той стороны ещё видны царапины.") },
	};

	/** Старые именные вещи: вид, место и модель. Числа дают общие правила. */
	struct FNamed
	{
		const TCHAR* Id;
		EHoeWeaponKind Kind;
		EHoeArmourClass Class;
		EHoeGearPlace Place;
		const TCHAR* Look;
	};

	const FNamed Named[] = {
		{ TEXT("WoodsmanCleaver"), K::TwoHanded, A::None, P::Weapon, TEXT("BaronAxe") },
		{ TEXT("TinkerPick"), K::TwoHanded, A::None, P::Weapon, TEXT("TrackMaul") },
		{ TEXT("ShardCutter"), K::Blade, A::None, P::Weapon, TEXT("CarverKnife") },
		{ TEXT("SleeperMaul"), K::TwoHanded, A::None, P::Weapon, TEXT("TrackMaul") },
		{ TEXT("SteamHatchet"), K::TwoHanded, A::None, P::Weapon, TEXT("BaronAxe") },
		{ TEXT("PitchHook"), K::Polearm, A::None, P::Weapon, TEXT("EmpirePike") },
		{ TEXT("LigatureSabre"), K::Blade, A::None, P::Weapon, TEXT("ResonatorBlade") },
		{ TEXT("SynodBroadsword"), K::Sword, A::None, P::Weapon, TEXT("SynodSword") },
		{ TEXT("HillPick"), K::TwoHanded, A::None, P::Weapon, TEXT("TrackMaul") },
		{ TEXT("DeadOreBlade"), K::Sword, A::None, P::Weapon, TEXT("BaronSabre") },
		{ TEXT("PitchCloak"), K::None, A::Light, P::Chest, TEXT("CarverJacket") },
		{ TEXT("StokerGauntlets"), K::None, A::Medium, P::Hands, TEXT("TrackGauntlets") },
		{ TEXT("RivetPauldron"), K::None, A::Medium, P::Chest, TEXT("TrackBrigandine") },
		{ TEXT("KilnMask"), K::None, A::Light, P::Head, TEXT("EchoMask") },
		{ TEXT("CarverBelt"), K::None, A::Light, P::Legs, TEXT("CarverBoots") },
		{ TEXT("BrassRailCorset"), K::None, A::Medium, P::Chest, TEXT("TinkerApron") },
		{ TEXT("TrackWardenBrig"), K::None, A::Medium, P::Chest, TEXT("TrackBrigandine") },
		{ TEXT("SynodCuirass"), K::None, A::Heavy, P::Chest, TEXT("SynodPlate") },
		{ TEXT("ShepherdCloak"), K::None, A::Light, P::Chest, TEXT("EchoRobe") },
		{ TEXT("SporeMask"), K::None, A::Light, P::Head, TEXT("EchoMask") },
	};

	struct FImplantOwner
	{
		const TCHAR* Id;
		const TCHAR* Faction;
	};

	const FImplantOwner ImplantOwners[] = {
		{ TEXT("ImplEyeAmber"), Train }, { TEXT("ImplEyeFog"), Tinkers }, { TEXT("ImplEyeShard"), Carvers }, { TEXT("ImplEyeSynod"), Synod },
		{ TEXT("ImplEar"), Carvers }, { TEXT("ImplEarBell"), Synod }, { TEXT("ImplEarEcho"), Echo }, { TEXT("ImplEarValve"), Train },
		{ TEXT("ImplGrip"), Empire }, { TEXT("ImplScar"), Carvers }, { TEXT("ImplHandPiston"), Barons }, { TEXT("ImplHandCleaver"), Tinkers },
		{ TEXT("ImplLungs"), Barons }, { TEXT("ImplHeartBellows"), Tinkers }, { TEXT("ImplHeartFurnace"), Train }, { TEXT("ImplHeartArk"), Echo },
		{ TEXT("CoreFrame"), Tinkers }, { TEXT("ImplSpineRail"), Train }, { TEXT("ImplSpineBuffer"), Synod }, { TEXT("ImplSpineSeam"), Carvers },
		{ TEXT("ImplLegQuiet"), Carvers }, { TEXT("ImplLegSpring"), Train }, { TEXT("ImplLegPiston"), Empire }, { TEXT("ImplLegStrut"), Synod },
	};

	const TCHAR* GetExtraId(EExtra Extra)
	{
		switch (Extra)
		{
			case X::Haft:  return TEXT("LarchHaft");
			case X::Stock: return TEXT("OakStock");
			case X::Rod:   return TEXT("ResonRod");
			case X::Valve: return TEXT("BoilerValve");
			default:       return TEXT("BrassRivets");
		}
	}

	void AddCost(FCost& Cost, const TCHAR* Id, int32 Count)
	{
		Cost.FindOrAdd(FName(Id)) += Count;
	}

	/** Металл по качеству: руда, горная сталь, мёртвая сталь. */
	void AddMetal(FCost& Cost, int32 Grade, int32 Mass)
	{
		if (Grade == 0)
		{
			AddCost(Cost, TEXT("AditOre"), 2 * Mass);
			AddCost(Cost, TEXT("PitCoal"), Mass);
			return;
		}
		AddCost(Cost, Grade <= 2 ? TEXT("HillSteel") : TEXT("DeadSteel"), Grade % 2 == 1 ? Mass : Mass + 1);
	}

	/** Сукно по качеству: шерсть, войлок, вощёное сукно. */
	void AddCloth(FCost& Cost, int32 Grade, int32 Mass)
	{
		switch (Grade)
		{
			case 0:  AddCost(Cost, TEXT("Wool"), 2 * Mass); break;
			case 1:  AddCost(Cost, TEXT("Felt"), Mass); break;
			default: AddCost(Cost, TEXT("WaxedCloth"), Mass + Grade - 2); break;
		}
	}

	float GetPlaceShare(EHoeGearPlace Place)
	{
		switch (Place)
		{
			case P::Head:  return 0.5f;
			case P::Hands: return 0.4f;
			case P::Legs:  return 0.6f;
			default:       return 1.0f;
		}
	}

	/** Числа вещи по виду и качеству. Одни и те же для образцов, именных и уникальных вещей. */
	void ApplyGearNumbers(FHoeItemDef& D)
	{
		static constexpr float Power[] = { 1.0f, 1.25f, 1.5f, 1.8f, 2.15f };
		static constexpr float WeaponDamage[] = { 0.0f, 8.0f, 16.0f, 26.0f, 38.0f };
		static constexpr int32 Durability[] = { 80, 110, 140, 180, 230 };
		const int32 Grade = static_cast<int32>(D.Grade);
		D.Durability = Durability[Grade];
		D.DamageBonusPct = 0.0f;
		D.RegenBonusPct = 0.0f;
		if (D.IsWeapon())
		{
			switch (D.WeaponKind)
			{
				case K::Sword:     D.Load = 1.6f; break;
				case K::Blade:     D.Load = 0.8f; break;
				case K::TwoHanded: D.Load = 4.5f; break;
				case K::Polearm:   D.Load = 3.2f; break;
				case K::Staff:     D.Load = 2.2f; break;
				case K::Shield:    D.Load = 5.5f; break;
				default:           D.Load = 5.0f; break;
			}
			if (D.WeaponKind == K::Shield)
			{
				D.Armour = 12.0f * Power[Grade];
				D.Durability += 40;
			}
			else
			{
				D.DamageBonusPct = WeaponDamage[Grade];
			}
			return;
		}
		const float Share = GetPlaceShare(D.ArmourPlace);
		switch (D.ArmourClass)
		{
			case A::Light:
				D.Armour = 3.0f * Share * Power[Grade];
				D.RegenBonusPct = 4.0f * Share * Power[Grade];
				D.Load = 2.0f * Share;
				break;
			case A::Medium:
				D.Armour = 5.5f * Share * Power[Grade];
				D.RegenBonusPct = 1.5f * Share * Power[Grade];
				D.Load = 5.0f * Share;
				break;
			default:
				D.Armour = 8.5f * Share * Power[Grade];
				D.RegenBonusPct = -3.0f * Share;
				D.Load = 9.0f * Share;
				break;
		}
	}

	/** Редкое и выше делают только по чертежам фракции. Ступень 12 у того, кто фракции никто. */
	int32 GetGradeFactionStep(EHoeItemGrade Grade)
	{
		static constexpr int32 Steps[] = { 0, 0, 14, 17, 20 };
		return Steps[static_cast<int32>(Grade)];
	}

	FHoeItemDef MakeGear(const FGearPattern& Pattern, EHoeItemGrade InGrade)
	{
		const int32 Grade = static_cast<int32>(InGrade);
		FHoeItemDef D;
		D.Pattern = FName(Pattern.Id);
		D.Look = D.Pattern;
		D.Id = FHoeCraftLibrary::MakeGradeId(D.Pattern, InGrade);
		D.DisplayName = Pattern.Name;
		D.Category = Pattern.Kind != K::None ? EHoeCraftCategory::Weapons : EHoeCraftCategory::Apparel;
		D.Grade = InGrade;
		D.WeaponKind = Pattern.Kind;
		D.ArmourClass = Pattern.Class;
		D.ArmourPlace = Pattern.Place;
		D.MasterNote = Pattern.Note;
		D.MinCraftTier = FHoeCraftLibrary::GetGradeCraftTier(InGrade);
		D.RequiredFactionId = FName(Pattern.Faction);
		D.MinFactionStep = GetGradeFactionStep(InGrade);
		ApplyGearNumbers(D);

		const bool bBig = Pattern.Place == P::Chest || Pattern.Kind == K::TwoHanded || Pattern.Kind == K::Shield || Pattern.Kind == K::SteamRifle;
		const int32 Mass = bBig ? 2 : 1;
		switch (Pattern.Class)
		{
			case A::Light:
				AddCloth(D.RawCost, Grade, Mass + 1);
				break;
			case A::Medium:
				AddCloth(D.RawCost, Grade, Mass);
				AddMetal(D.RawCost, Grade, 1);
				break;
			default:
				AddMetal(D.RawCost, Grade, Pattern.Class == A::Heavy ? Mass + 1 : Mass);
				break;
		}
		// Обычную вещь делают без заготовок: вместо древка, ложи и стержня идёт простое бревно.
		if (Pattern.Extra != X::None && Grade > 0)
		{
			AddCost(D.RawCost, GetExtraId(Pattern.Extra), 1);
		}
		else if (Pattern.Extra == X::Haft || Pattern.Extra == X::Stock || Pattern.Extra == X::Rod)
		{
			AddCost(D.RawCost, TEXT("LarchLog"), 1);
		}
		if (Grade >= 3)
		{
			AddCost(D.RawCost, TEXT("LiveLigature"), Grade - 2);
		}
		if (Grade == 4)
		{
			AddCost(D.RawCost, TEXT("OkovyeSeal"), 1);
		}
		D.BrassCost = Mass * (1 + Grade);
		return D;
	}

	/** Сила импланта растёт, его изъян остаётся прежним. */
	void ScaleImplant(FHoeItemDef& D, float Scale)
	{
		for (float* Value : { &D.DamageBonusPct, &D.RegenBonusPct, &D.MoveBonusPct, &D.JumpBonusPct, &D.CarryBonus })
		{
			*Value = *Value > 0.0f ? *Value * Scale : *Value;
		}
	}

	FHoeItemDef MakeImplantGrade(const FHoeItemDef& Base, EHoeItemGrade Grade)
	{
		static constexpr float Power[] = { 1.0f, 1.25f, 1.5f, 1.8f, 2.15f };
		const int32 To = static_cast<int32>(Grade);
		const int32 From = static_cast<int32>(Base.Grade);
		FHoeItemDef D = Base;
		D.Pattern = Base.Id;
		D.Look = Base.Id;
		// Код исходного качества не меняется: он уже лежит в сохранениях.
		D.Id = To == From ? Base.Id : FHoeCraftLibrary::MakeGradeId(Base.Id, Grade);
		D.DisplayName.RemoveFromStart(TEXT("Имплант: "));
		D.Grade = Grade;
		D.MinCraftTier = FHoeCraftLibrary::GetGradeCraftTier(Grade);
		D.BrassCost = FMath::Max(1, Base.BrassCost + To - From);
		D.VeinCost = FMath::Max(1, Base.VeinCost + (To - From) / 2);
		ScaleImplant(D, Power[To] / Power[From]);
		switch (Grade)
		{
			case EHoeItemGrade::Samovar:      D.RawCost = { { "LiveOre", 1 } }; break;
			case EHoeItemGrade::Skilled:      D.RawCost = { { "LiveOre", 2 }, { "HeatherHoney", 1 } }; break;
			case EHoeItemGrade::Guild:        D.RawCost = { { "LiveOre", 2 }, { "FishGlue", 1 } }; break;
			case EHoeItemGrade::Ligature:     D.RawCost = { { "LiveLigature", 1 }, { "FishGlue", 1 } }; break;
			case EHoeItemGrade::SynodStamped: D.RawCost = { { "LiveLigature", 2 }, { "FishGlue", 2 }, { "DeadSteel", 1 } }; break;
		}
		// Протез конечности крупнее: в нём есть и металл.
		if (D.ImplantSlot == EHoeImplantSlot::Hands || D.ImplantSlot == EHoeImplantSlot::Legs)
		{
			AddMetal(D.RawCost, To, 1);
		}
		const FImplantOwner* Owner = Algo::FindByPredicate(ImplantOwners, [&Base](const FImplantOwner& Item) { return Base.Id == FName(Item.Id); });
		if (ensure(Owner))
		{
			D.RequiredFactionId = FName(Owner->Faction);
			D.MinFactionStep = GetGradeFactionStep(Grade);
		}
		return D;
	}

	FHoeItemDef MakeFittedImplant(const FHoeItemDef& Fresh, int32 Fit)
	{
		// Три притирки дают 18%: чуть меньше, чем следующее качество.
		FHoeItemDef D = Fresh;
		D.Fit = Fit;
		D.Id = FName(*FString::Printf(TEXT("%s+%d"), *Fresh.Id.ToString(), Fit));
		D.DisplayName += FString::Printf(TEXT(" +%d"), Fit);
		D.MinCraftTier = FMath::Min(100, Fresh.MinCraftTier + 3 * Fit);
		ScaleImplant(D, 1.0f + 0.06f * Fit);
		return D;
	}

	FHoeItemDef MakePart(const TCHAR* Id, const TCHAR* Name, EHoeItemGrade Grade, int32 Tier, const TCHAR* Note, FCost Cost)
	{
		FHoeItemDef D;
		D.Id = FName(Id);
		D.DisplayName = Name;
		D.Category = EHoeCraftCategory::Parts;
		D.Grade = Grade;
		D.MinCraftTier = Tier;
		D.MasterNote = Note;
		D.RawCost = MoveTemp(Cost);
		return D;
	}

	FHoeItemDef* FindIn(TArray<FHoeItemDef>& Catalog, const TCHAR* Id)
	{
		return Catalog.FindByPredicate([Wanted = FName(Id)](const FHoeItemDef& Def) { return Def.Id == Wanted; });
	}

	void SetUse(TArray<FHoeItemDef>& Catalog, const TCHAR* Id, float Heal, int32 Cleanse)
	{
		if (FHoeItemDef* D = FindIn(Catalog, Id))
		{
			D->HealAmount = Heal;
			D->TaintCleanse = Cleanse;
		}
	}
}

void FHoeCraftLibrary::AddGearCatalog(TArray<FHoeItemDef>& C)
{
	using namespace HoeGearCatalog;

	for (const FNamed& Item : Named)
	{
		FHoeItemDef* D = FindIn(C, Item.Id);
		if (ensure(D))
		{
			D->WeaponKind = Item.Kind;
			D->ArmourClass = Item.Class;
			D->ArmourPlace = Item.Place;
			D->Look = FName(Item.Look);
			D->MinCraftTier = GetGradeCraftTier(D->Grade);
			ApplyGearNumbers(*D);
		}
	}

	// Импланты: из образца в исходном качестве выводятся все пять, из каждого качества три притирки.
	TArray<FHoeItemDef> Implants;
	for (int32 Index = C.Num() - 1; Index >= 0; --Index)
	{
		if (C[Index].bImplant)
		{
			Implants.Insert(C[Index], 0);
			C.RemoveAt(Index);
		}
	}
	for (const FHoeItemDef& Implant : Implants)
	{
		for (int32 Grade = 0; Grade < GradeCount; ++Grade)
		{
			const FHoeItemDef Fresh = MakeImplantGrade(Implant, static_cast<EHoeItemGrade>(Grade));
			C.Add(Fresh);
			for (int32 Fit = 1; Fit <= MaxFit; ++Fit)
			{
				C.Add(MakeFittedImplant(Fresh, Fit));
			}
		}
	}

	SetUse(C, TEXT("AgraBandage"), 35.0f, 0);
	SetUse(C, TEXT("CopperCandle"), 0.0f, 2);
	SetUse(C, TEXT("SaltedFish"), 15.0f, 0);
	SetUse(C, TEXT("HeatherMead"), 5.0f, 0);
	SetUse(C, TEXT("PilgrimBedroll"), 25.0f, 0);

	using G = EHoeItemGrade;
	C.Add(MakePart(TEXT("LarchHaft"), TEXT("Лиственничное древко"), G::Samovar, 0,
		TEXT("Вымочено, просмолено, не ведёт"), { { "LarchLog", 2 }, { "LarchResin", 1 } }));
	C.Add(MakePart(TEXT("Felt"), TEXT("Войлок"), G::Samovar, 0,
		TEXT("Шерсть с сеном, валяют ногами и песнями"), { { "Wool", 3 }, { "MeadowHay", 1 } }));
	C.Add(MakePart(TEXT("FishGlue"), TEXT("Рыбий клей"), G::Skilled, 0,
		TEXT("Жестянщики кладут его в шов: держит жилу и не гниёт"), { { "Fish", 2 }, { "SeaSalt", 1 } }));
	C.Add(MakePart(TEXT("OakStock"), TEXT("Дубовая ложа"), G::Skilled, 5,
		TEXT("Дуб с верфи: раз держит море, удержит и отдачу"), { { "YardOak", 2 }, { "LarchResin", 1 } }));
	C.Add(MakePart(TEXT("WaxedCloth"), TEXT("Вощёное сукно"), G::Guild, 20,
		TEXT("Воск с вересковых сот, смола из бора: ни дождь, ни пепел"), { { "Felt", 1 }, { "LarchResin", 1 }, { "HeatherHoney", 1 } }));
	C.Add(MakePart(TEXT("DeadSteel"), TEXT("Мёртвая сталь"), G::Guild, 35,
		TEXT("Закалена в рассоле. Не помнит руки и не берёт Тлен"), { { "DeadOre", 2 }, { "HillSteel", 1 }, { "SeaSalt", 1 } }));
	FHoeItemDef Ligature = MakePart(TEXT("LiveLigature"), TEXT("Живая лигатура"), G::Ligature, 45,
		TEXT("Сплав руды и жилы. Остывает, но не до конца"), { { "LiveOre", 3 }, { "SporeCore", 1 }, { "PitCoal", 2 } });
	Ligature.VeinCost = 1;
	Ligature.TaintGain = 1;
	C.Add(MoveTemp(Ligature));

	for (const FGearPattern& Pattern : Patterns)
	{
		for (int32 Grade = 0; Grade < GradeCount; ++Grade)
		{
			C.Add(MakeGear(Pattern, static_cast<EHoeItemGrade>(Grade)));
		}
	}
	for (const FUnique& Unique : Uniques)
	{
		const FGearPattern* Pattern = Algo::FindByPredicate(Patterns, [&Unique](const FGearPattern& Item) { return FCString::Strcmp(Item.Id, Unique.Pattern) == 0; });
		if (!ensure(Pattern))
		{
			continue;
		}
		FHoeItemDef D = MakeGear(*Pattern, EHoeItemGrade::SynodStamped);
		D.Id = FName(Unique.Id);
		D.Pattern = D.Id;
		D.DisplayName = Unique.Name;
		D.MasterNote = Unique.Note;
		D.bUnique = true;
		D.Trait = Unique.Trait;
		D.MinCraftTier = UniqueCraftTier;
		D.MinFactionStep = 22;
		D.BrassCost += 6;
		D.VeinCost = 3;
		AddCost(D.RawCost, Unique.Heart, 1);
		AddCost(D.RawCost, TEXT("LiveLigature"), 1);
		C.Add(MoveTemp(D));
	}
}
