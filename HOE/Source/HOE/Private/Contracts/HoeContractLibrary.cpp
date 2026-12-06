#include "Contracts/HoeContractLibrary.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Contracts/HoeContractCatalogAsset.h"
#include "Craft/HoeCraftLibrary.h"
#include "Enemy/HoeDummyEnemy.h"
#include "Enemy/HoePressurerEnemy.h"
#include "Enemy/HoeShieldbearerEnemy.h"
#include "Enemy/HoeWalkerEnemy.h"
#include "Settings/HoeCombatSettings.h"

namespace
{
	TArray<FHoeContractDef>& GetRumorContractsMutable()
	{
		static TArray<FHoeContractDef> RuntimeRumors;
		return RuntimeRumors;
	}
}

FHoeContractDef FHoeContractDef::MakeCollectRaw(
	const TCHAR* InId,
	const TCHAR* InTitle,
	FName InFactionId,
	int32 InRequireBrass,
	int32 InRequireVein,
	int32 InRewardWheels,
	int32 InRepGain,
	int32 InRewardBrass,
	int32 InRewardVein,
	const TCHAR* InBriefing)
{
	FHoeContractDef D;
	D.Id = InId ? InId : TEXT("");
	D.Title = FText::FromString(InTitle ? InTitle : TEXT(""));
	D.Briefing = InBriefing ? InBriefing : TEXT("");
	D.Type = EHoeContractType::Collect;
	D.FactionId = InFactionId;
	D.RequireBrass = InRequireBrass;
	D.RequireVein = InRequireVein;
	D.RewardWheels = InRewardWheels;
	D.RepGain = InRepGain;
	D.RewardBrass = InRewardBrass;
	D.RewardVein = InRewardVein;
	return D;
}

FHoeContractDef FHoeContractDef::MakeCollectItem(
	const TCHAR* InId,
	const TCHAR* InTitle,
	FName InFactionId,
	FName InRequireItemId,
	int32 InRequireItemCount,
	int32 InRewardWheels,
	int32 InRepGain,
	int32 InRewardBrass,
	int32 InRewardVein,
	const TCHAR* InBriefing)
{
	FHoeContractDef D;
	D.Id = InId ? InId : TEXT("");
	D.Title = FText::FromString(InTitle ? InTitle : TEXT(""));
	D.Briefing = InBriefing ? InBriefing : TEXT("");
	D.Type = EHoeContractType::Collect;
	D.FactionId = InFactionId;
	D.RequireItemId = InRequireItemId;
	D.RequireItemCount = InRequireItemCount;
	D.RewardWheels = InRewardWheels;
	D.RepGain = InRepGain;
	D.RewardBrass = InRewardBrass;
	D.RewardVein = InRewardVein;
	return D;
}

FHoeContractDef FHoeContractDef::MakeKill(
	const TCHAR* InId,
	const TCHAR* InTitle,
	FName InFactionId,
	FName InTargetEnemyTag,
	int32 InKillCount,
	int32 InRewardWheels,
	int32 InRepGain,
	int32 InRewardBrass,
	int32 InRewardVein,
	const TCHAR* InBriefing)
{
	FHoeContractDef D;
	D.Id = InId ? InId : TEXT("");
	D.Title = FText::FromString(InTitle ? InTitle : TEXT(""));
	D.Briefing = InBriefing ? InBriefing : TEXT("");
	D.Type = EHoeContractType::Kill;
	D.FactionId = InFactionId;
	D.TargetEnemyTag = InTargetEnemyTag;
	D.KillCount = InKillCount;
	D.RewardWheels = InRewardWheels;
	D.RepGain = InRepGain;
	D.RewardBrass = InRewardBrass;
	D.RewardVein = InRewardVein;
	return D;
}

FHoeContractDef FHoeContractDef::MakeExplore(
	const TCHAR* InId,
	const TCHAR* InTitle,
	FName InFactionId,
	FName InLandmarkTag,
	int32 InExploreCount,
	int32 InRewardWheels,
	int32 InRepGain,
	int32 InRewardBrass,
	int32 InRewardVein,
	const TCHAR* InBriefing)
{
	FHoeContractDef D;
	D.Id = InId ? InId : TEXT("");
	D.Title = FText::FromString(InTitle ? InTitle : TEXT(""));
	D.Briefing = InBriefing ? InBriefing : TEXT("");
	D.Type = EHoeContractType::Explore;
	D.FactionId = InFactionId;
	D.TargetLandmarkTag = InLandmarkTag;
	D.ExploreCount = InExploreCount;
	D.RewardWheels = InRewardWheels;
	D.RepGain = InRepGain;
	D.RewardBrass = InRewardBrass;
	D.RewardVein = InRewardVein;
	return D;
}

void FHoeContractLibrary::BuildDefaultCatalog(TArray<FHoeContractDef>& OutContracts)
{
	OutContracts.Reset();
	OutContracts.Reserve(30);

	const FName Tinkers = UHoeFactionComponent::TinkersFactionId;
	const FName Synod = UHoeFactionComponent::SynodFactionId;
	const FName Train = UHoeFactionComponent::EternalTrainFactionId;

	// =========================================================================
	// 1. ПОСТАВКИ И РЕМЕСЛЕННЫЙ ЗАКАЗ (Collect — 10 контрактов, #1..#10)
	// =========================================================================
	OutContracts.Add(FHoeContractDef::MakeCollectRaw(
		TEXT("TinTribute"), TEXT("Жестяная повинность"), Tinkers,
		2, 0, 25, 4, 0, 1,
		TEXT("Цех просит два куска чистого лома на заплаты обшивки вагона")));
	OutContracts.Add(FHoeContractDef::MakeCollectRaw(
		TEXT("SynodLedger"), TEXT("Синодская опись"), Synod,
		0, 2, 30, 4, 2, 0,
		TEXT("Сдать два свежих среза жилы под сургуч переписчика Отца Меди")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("RivetBatch"), TEXT("Пакет клёпки для рельса"), Tinkers,
		TEXT("BrassRivets"), 1, 35, 4, 0, 1,
		TEXT("Отковать на верстаке связку латунной заклёпки для настила перрона")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("WardSeals"), TEXT("Пломбы Отца Меди"), Synod,
		TEXT("SynodWard"), 1, 40, 5, 1, 0,
		TEXT("Изготовить и предъявить оберег-лицензию Синода установленного образца")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("AgraDressings"), TEXT("Перевязь в санитарный вагон"), Tinkers,
		TEXT("AgraBandage"), 1, 35, 4, 0, 1,
		TEXT("Агра ждёт чистый путевой бинт для смены обходчиков третьего вагона")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("ValveOrder"), TEXT("Штуцеры парового котла"), Train,
		TEXT("SteamFitting"), 1, 35, 4, 1, 0,
		TEXT("Кочегар Ефим примет точёный паровой штуцер до следующего гудка")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("LensForSignal"), TEXT("Линза для семафора"), Train,
		TEXT("SemaphoreLens"), 1, 45, 5, 0, 1,
		TEXT("Туман съел стекло на входной стрелке — нужна новая янтарная линза")));
	OutContracts.Add(FHoeContractDef::MakeCollectItem(
		TEXT("CryoSample"), TEXT("Сосуд сорока часов"), Synod,
		TEXT("CryoVeinPhial"), 1, 50, 5, 2, 0,
		TEXT("Консервировать живой срез в капсуле 48 ч для архива собора")));
	OutContracts.Add(FHoeContractDef::MakeCollectRaw(
		TEXT("HeavyScrapQuota"), TEXT("Тяжёлый лом депо"), Tinkers,
		5, 0, 45, 5, 0, 2,
		TEXT("Собрать пять единиц корабельной латуни у осыпей Леса Осколков")));
	OutContracts.Add(FHoeContractDef::MakeCollectRaw(
		TEXT("PureVeinTithe"), TEXT("Десятина живого среза"), Synod,
		2, 3, 55, 6, 1, 0,
		TEXT("Полный пай латуни и жилы для карантинной казны Бор-Пассажа")));

	// =========================================================================
	// 2. ЗАЧИСТКА, ДОЗОР И ПОЩАДА (Kill — 10 контрактов, #11..#20)
	// =========================================================================
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("ClearRailPack"), TEXT("Очистка колеи от гончих"), Train,
		TEXT("Walker"), 2, 35, 4, 1, 0,
		TEXT("Сбить двух ходунов-гончих с насыпи узкоколейки клинком или паром")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("CordonBreakers"), TEXT("Прорыв щитового заслона"), Tinkers,
		TEXT("Shieldbearer"), 1, 45, 5, 2, 0,
		TEXT("Сломить упор одного щитоносца толчком у обрыва или заходом за спину")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("FlankHunters"), TEXT("Отстрел загонщиков у вырубки"), Synod,
		TEXT("Pressurer"), 2, 45, 5, 0, 1,
		TEXT("Поймать на парировании двух загонщиков с парной серией ударов")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("PerimeterSweep"), TEXT("Зачистка ближнего периметра"), Tinkers,
		NAME_None, 3, 35, 4, 1, 0,
		TEXT("Убрать любые три враждебные цели вокруг стоянки ремесленников")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("SynodQuarantine"), TEXT("Карантинный отсев Шва"), Synod,
		NAME_None, 4, 50, 5, 0, 1,
		TEXT("Ликвидировать четырёх носителей дикого резонанса в полосе бора")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("DepotGuardDuty"), TEXT("Дозор у тормозного башмака"), Train,
		TEXT("Walker"), 3, 45, 5, 2, 0,
		TEXT("Удержать подступы к вагонам от трёх одичавших ходунов")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("BastionCull"), TEXT("Снятие латунных латников"), Synod,
		TEXT("Shieldbearer"), 2, 60, 6, 3, 0,
		TEXT("Упокоить двух тяжёлых щитоносцев старого караула и вернуть клейма")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("HoundPackHunt"), TEXT("Гон у старой смолокурни"), Tinkers,
		TEXT("Pressurer"), 3, 55, 6, 0, 2,
		TEXT("Разбить тройку быстрых загонщиков у паровых бочек смолокурни")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("AshWoodsPurge"), TEXT("Большая облава Пепельного бора"), Synod,
		NAME_None, 5, 65, 6, 2, 1,
		TEXT("Пять подтверждённых целей любого ранга до прихода высокой Яви")));
	OutContracts.Add(FHoeContractDef::MakeKill(
		TEXT("MercyForLost"), TEXT("Быстрое упокоение"), Tinkers,
		NAME_None, 2, 30, 4, 0, 1,
		TEXT("Прекратить мучения двоих изломанных в бору без лишней жестокости")));

	// =========================================================================
	// 3. РАЗВЕДКА ВЕХ И ЧУТЬЁ МЕТАЛЛА (Explore — 10 контрактов, #21..#30)
	// =========================================================================
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("SurveyShardWoods"), TEXT("Промер Леса Осколков"), Synod,
		TEXT("ShardWoods"), 1, 35, 4, 1, 0,
		TEXT("Снять память металла с межевой вехи в подзоне Леса Осколков [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("SurveyPitchKiln"), TEXT("Осмотр Смолокуренной вырубки"), Tinkers,
		TEXT("PitchKiln"), 1, 35, 4, 0, 1,
		TEXT("Проверить резонансный столб у старых печей Смолокуренной вырубки [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("SurveyShrineLake"), TEXT("След у Капища-озера"), Synod,
		TEXT("ShrineLake"), 1, 40, 5, 0, 1,
		TEXT("Считать отзвук затопленного монолита на вехе Капища-озера [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("FieldWaystoneCheck"), TEXT("Сверка межевого столба"), Train,
		NAME_None, 1, 30, 4, 1, 0,
		TEXT("Приложить ладонь к любой межевой вехе бора и сверить гул рельса [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("DoubleLinePatrol"), TEXT("Двойной обход ветки"), Train,
		NAME_None, 2, 45, 5, 2, 0,
		TEXT("Обойти и отметить две межевые вехи вдоль узкоколейного кольца [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("FullLoopRecon"), TEXT("Круговой промер Бор-Пассажа"), Train,
		NAME_None, 3, 65, 6, 2, 1,
		TEXT("Полный рейс по трём вехам кольца: Осколки, Вырубка и Капище-озеро [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("MetalMemoryTrace"), TEXT("Память треснувшей рельсы"), Tinkers,
		NAME_None, 1, 35, 4, 0, 1,
		TEXT("Расшифровать тепловой след последнего прохода на межевой вехе [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("SynodTriangulation"), TEXT("Триангуляция фона Синода"), Synod,
		NAME_None, 2, 50, 5, 2, 0,
		TEXT("Снять две засечки резонансного фона для карты капелланов [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("KilnLostBrigade"), TEXT("Дело пропавшей смены смолокуров"), Tinkers,
		TEXT("PitchKiln"), 1, 45, 5, 2, 0,
		TEXT("Найти по памяти металла последний сигнал артели на вехе Вырубки [E]")));
	OutContracts.Add(FHoeContractDef::MakeExplore(
		TEXT("ArkEchoReading"), TEXT("Замер дыхания Ковчега"), Train,
		TEXT("ShardWoods"), 1, 45, 5, 0, 1,
		TEXT("Записать гармонику обшивки Ковчега у вехи Леса Осколков [E]")));
}

const TArray<FHoeContractDef>& FHoeContractLibrary::GetBaseCatalog()
{
	if (const UHoeContractCatalogAsset* Asset = UHoeCombatSettings::Get().ContractCatalogAsset.LoadSynchronous())
	{
		if (Asset->Contracts.Num() > 0)
		{
			return Asset->Contracts;
		}
	}

	static TArray<FHoeContractDef> DefaultCatalog;
	if (DefaultCatalog.Num() == 0)
	{
		BuildDefaultCatalog(DefaultCatalog);
	}
	return DefaultCatalog;
}

TArray<FHoeContractDef> FHoeContractLibrary::GetAvailableContracts()
{
	TArray<FHoeContractDef> Combined = GetBaseCatalog();
	for (const FHoeContractDef& Rumor : GetRumorContractsMutable())
	{
		bool bExists = false;
		for (const FHoeContractDef& Existing : Combined)
		{
			if (Existing.Id == Rumor.Id)
			{
				bExists = true;
				break;
			}
		}
		if (!bExists)
		{
			Combined.Add(Rumor);
		}
	}
	return Combined;
}

bool FHoeContractLibrary::FindById(const FString& ContractId, FHoeContractDef& OutContract, int32* OutZeroBasedIndex)
{
	if (ContractId.IsEmpty())
	{
		return false;
	}

	const TArray<FHoeContractDef> All = GetAvailableContracts();
	for (int32 i = 0; i < All.Num(); ++i)
	{
		if (All[i].Id == ContractId)
		{
			OutContract = All[i];
			if (OutZeroBasedIndex)
			{
				*OutZeroBasedIndex = i;
			}
			return true;
		}
	}
	return false;
}

bool FHoeContractLibrary::RegisterRumorContract(const FHoeContractDef& NewContract)
{
	if (NewContract.Id.IsEmpty())
	{
		return false;
	}

	FHoeContractDef Dummy;
	if (FindById(NewContract.Id, Dummy))
	{
		return false;
	}

	GetRumorContractsMutable().Add(NewContract);
	return true;
}

const TCHAR* FHoeContractLibrary::GetTypeLabel(EHoeContractType Type)
{
	switch (Type)
	{
		case EHoeContractType::Collect: return TEXT("Сбор");
		case EHoeContractType::Kill:    return TEXT("Зачистка");
		case EHoeContractType::Explore: return TEXT("Разведка");
		default:                        return TEXT("Договор");
	}
}

FString FHoeContractLibrary::GetEnemyTagLabel(FName EnemyTag)
{
	if (EnemyTag == TEXT("Walker"))       return TEXT("ходунов/гончих");
	if (EnemyTag == TEXT("Pressurer"))    return TEXT("загонщиков");
	if (EnemyTag == TEXT("Shieldbearer")) return TEXT("щитоносцев");
	return TEXT("любых врагов");
}

FString FHoeContractLibrary::GetLandmarkTagLabel(FName LandmarkTag)
{
	if (LandmarkTag == TEXT("ShardWoods")) return TEXT("Лес Осколков");
	if (LandmarkTag == TEXT("PitchKiln"))  return TEXT("Смолокуренная вырубка");
	if (LandmarkTag == TEXT("ShrineLake")) return TEXT("Капище-озеро");
	return TEXT("любая межевая веха");
}

FString FHoeContractLibrary::FormatRequirement(const FHoeContractDef& Contract, int32 CurrentProgress, const UHoeInventoryComponent* Inventory)
{
	if (Contract.Type == EHoeContractType::Collect)
	{
		TArray<FString> Parts;
		if (!Contract.RequireItemId.IsNone() && Contract.RequireItemCount > 0)
		{
			const FHoeItemDef* ItemDef = FHoeCraftLibrary::Find(Contract.RequireItemId);
			const FString ItemName = ItemDef ? ItemDef->DisplayName : Contract.RequireItemId.ToString();
			if (Inventory)
			{
				Parts.Add(FString::Printf(TEXT("%s %d/%d"),
					*ItemName,
					FMath::Min(Inventory->CountOf(Contract.RequireItemId), Contract.RequireItemCount),
					Contract.RequireItemCount));
			}
			else
			{
				Parts.Add(FString::Printf(TEXT("%s ×%d"), *ItemName, Contract.RequireItemCount));
			}
		}
		if (Contract.RequireBrass > 0)
		{
			if (Inventory)
			{
				Parts.Add(FString::Printf(TEXT("латунь %d/%d"),
					FMath::Min(Inventory->CountOf(FHoeCraftLibrary::BrassId()), Contract.RequireBrass),
					Contract.RequireBrass));
			}
			else
			{
				Parts.Add(FString::Printf(TEXT("латунь ×%d"), Contract.RequireBrass));
			}
		}
		if (Contract.RequireVein > 0)
		{
			if (Inventory)
			{
				Parts.Add(FString::Printf(TEXT("жила %d/%d"),
					FMath::Min(Inventory->CountOf(FHoeCraftLibrary::VeinId()), Contract.RequireVein),
					Contract.RequireVein));
			}
			else
			{
				Parts.Add(FString::Printf(TEXT("жила ×%d"), Contract.RequireVein));
			}
		}
		return Parts.Num() > 0 ? FString::Join(Parts, TEXT(", ")) : TEXT("предъявить у кассы");
	}

	if (Contract.Type == EHoeContractType::Kill)
	{
		const int32 Target = FMath::Max(1, Contract.KillCount);
		return FString::Printf(TEXT("устранить %s: %d/%d"),
			*GetEnemyTagLabel(Contract.TargetEnemyTag),
			FMath::Clamp(CurrentProgress, 0, Target),
			Target);
	}

	const int32 Target = FMath::Max(1, Contract.ExploreCount);
	return FString::Printf(TEXT("промер вехи (%s): %d/%d"),
		*GetLandmarkTagLabel(Contract.TargetLandmarkTag),
		FMath::Clamp(CurrentProgress, 0, Target),
		Target);
}

FString FHoeContractLibrary::FormatReward(const FHoeContractDef& Contract)
{
	TArray<FString> Parts;
	if (Contract.RewardWheels > 0)
	{
		Parts.Add(FString::Printf(TEXT("+%d колёс"), Contract.RewardWheels));
	}
	if (Contract.RewardBrass > 0)
	{
		Parts.Add(FString::Printf(TEXT("+%d лат."), Contract.RewardBrass));
	}
	if (Contract.RewardVein > 0)
	{
		Parts.Add(FString::Printf(TEXT("+%d жилы"), Contract.RewardVein));
	}
	if (!Contract.FactionId.IsNone() && Contract.RepGain > 0)
	{
		Parts.Add(FString::Printf(TEXT("%s +%d"),
			*UHoeFactionComponent::GetFactionDisplayName(Contract.FactionId).ToString(),
			Contract.RepGain));
	}
	return FString::Join(Parts, TEXT(", "));
}

bool FHoeContractLibrary::MatchesEnemyTarget(const AActor* DeadEnemy, FName TargetEnemyTag)
{
	if (!DeadEnemy || !DeadEnemy->IsA<AHoeDummyEnemy>())
	{
		return false;
	}
	if (TargetEnemyTag.IsNone())
	{
		return true;
	}
	if (TargetEnemyTag == TEXT("Shieldbearer"))
	{
		return DeadEnemy->IsA<AHoeShieldbearerEnemy>();
	}
	if (TargetEnemyTag == TEXT("Pressurer"))
	{
		return DeadEnemy->IsA<AHoePressurerEnemy>();
	}
	if (TargetEnemyTag == TEXT("Walker"))
	{
		return DeadEnemy->IsA<AHoeWalkerEnemy>();
	}
	return DeadEnemy->Tags.Contains(TargetEnemyTag);
}

bool FHoeContractLibrary::IsReadyToTurnIn(const FHoeContractDef& Contract, int32 CurrentProgress, const UHoeInventoryComponent* Inventory)
{
	if (Contract.Type == EHoeContractType::Collect)
	{
		if (!Inventory)
		{
			return false;
		}
		if (!Contract.RequireItemId.IsNone() && Contract.RequireItemCount > 0 &&
			!Inventory->HasAtLeast(Contract.RequireItemId, Contract.RequireItemCount))
		{
			return false;
		}
		if (Contract.RequireBrass > 0 && !Inventory->HasAtLeast(FHoeCraftLibrary::BrassId(), Contract.RequireBrass))
		{
			return false;
		}
		if (Contract.RequireVein > 0 && !Inventory->HasAtLeast(FHoeCraftLibrary::VeinId(), Contract.RequireVein))
		{
			return false;
		}
		return true;
	}

	if (Contract.Type == EHoeContractType::Kill)
	{
		return CurrentProgress >= FMath::Max(1, Contract.KillCount);
	}

	return CurrentProgress >= FMath::Max(1, Contract.ExploreCount);
}
