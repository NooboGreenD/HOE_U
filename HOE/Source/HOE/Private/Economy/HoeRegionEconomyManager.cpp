#include "Economy/HoeRegionEconomyManager.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Craft/HoeCraftLibrary.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "Persistence/HoePersistenceSubsystem.h"
#include "Settings/HoeCombatSettings.h"
#include "Train/HoeTrainSegment.h"
#include "Weather/HoeWeatherDirector.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeEconomy, Log, All);

AHoeRegionEconomyManager::AHoeRegionEconomyManager()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHoeRegionEconomyManager::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(AHoeRegionEconomyManager, AuctionLots);
	DOREPLIFETIME(AHoeRegionEconomyManager, Guilds);
}

AHoeRegionEconomyManager* AHoeRegionEconomyManager::GetOrSpawn(UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}

	if (AActor* Found = UGameplayStatics::GetActorOfClass(World, AHoeRegionEconomyManager::StaticClass()))
	{
		return Cast<AHoeRegionEconomyManager>(Found);
	}

	if (World->GetNetMode() == NM_Client)
	{
		return nullptr;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	return World->SpawnActor<AHoeRegionEconomyManager>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
}

const AHoeRegionEconomyManager* AHoeRegionEconomyManager::Find(const UWorld* World)
{
	if (!World)
	{
		return nullptr;
	}
	return Cast<AHoeRegionEconomyManager>(UGameplayStatics::GetActorOfClass(World, AHoeRegionEconomyManager::StaticClass()));
}

void AHoeRegionEconomyManager::BeginPlay()
{
	Super::BeginPlay();

	if (HasAuthority())
	{
		bool bLoaded = false;
		if (UHoeCombatSettings::Get().bEnableAutoPersistence)
		{
			if (UWorld* World = GetWorld())
			{
				if (UHoePersistenceSubsystem* Persist = World->GetSubsystem<UHoePersistenceSubsystem>())
				{
					bLoaded = Persist->LoadRegionSnapshot(this);
				}
			}
		}

		if (!bLoaded && AuctionLots.Num() == 0)
		{
			SeedStationSupplyLots();
		}
	}
}

void AHoeRegionEconomyManager::SeedStationSupplyLots()
{
	auto AddSeed = [this](const TCHAR* Seller, const TCHAR* ItemIdStr, int32 Count, int32 Price)
	{
		FHoeAuctionLot Lot;
		Lot.LotId = NextLotId++;
		Lot.RegionId = TEXT("AshPine");
		Lot.SellerCallsign = Seller;
		Lot.ItemId = FName(ItemIdStr);
		Lot.ItemDisplayName = ResolveItemDisplayName(Lot.ItemId);
		Lot.Count = Count;
		Lot.PriceWheels = Price;
		Lot.bStationSupply = true;
		AuctionLots.Add(Lot);
	};

	AddSeed(TEXT("Лазарет Бор-Пассажа"), TEXT("CleanVein"), 1, 18);
	AddSeed(TEXT("Артель Вырубки"), TEXT("WoodsmanCleaver"), 1, 20);
	AddSeed(TEXT("Склад Бор-Пассажа"), TEXT("PitchCloak"), 1, 16);
	AddSeed(TEXT("Смотритель Семафора"), TEXT("VeinLantern"), 1, 26);

	UE_LOG(LogHoeEconomy, Log, TEXT("[HOE] Провинциальный аукцион «Пепельный бор» открыт: стартовых лотов %d"), AuctionLots.Num());
}

FString AHoeRegionEconomyManager::ResolveItemDisplayName(FName ItemId)
{
	if (ItemId == FHoeCraftLibrary::BrassId())
	{
		return TEXT("Латунный лом");
	}
	if (ItemId == FHoeCraftLibrary::VeinId())
	{
		return TEXT("Живая жила (срез 48ч)");
	}
	if (const FHoeItemDef* Def = FHoeCraftLibrary::Find(ItemId))
	{
		return Def->DisplayName;
	}
	return ItemId.ToString();
}

const FHoeGuildRecord* AHoeRegionEconomyManager::FindGuildById(int32 InGuildId) const
{
	if (InGuildId <= 0)
	{
		return nullptr;
	}
	for (const FHoeGuildRecord& G : Guilds)
	{
		if (G.GuildId == InGuildId)
		{
			return &G;
		}
	}
	return nullptr;
}

FHoeGuildRecord* AHoeRegionEconomyManager::FindGuildByIdMutable(int32 InGuildId)
{
	if (InGuildId <= 0)
	{
		return nullptr;
	}
	for (FHoeGuildRecord& G : Guilds)
	{
		if (G.GuildId == InGuildId)
		{
			return &G;
		}
	}
	return nullptr;
}

bool AHoeRegionEconomyManager::ValidateGuildName(const FString& CandidateName, FString& OutReason)
{
	const FString Trimmed = CandidateName.TrimStartAndEnd();
	// Этап 1: длина и непустота.
	if (Trimmed.Len() < 3 || Trimmed.Len() > 32)
	{
		OutReason = TEXT("Название цеха должно быть от 3 до 32 символов");
		return false;
	}

	// Этап 2: базовый стоп-лист анти-токсичности (docs/04 §13).
	const FString Lower = Trimmed.ToLower();
	static const TCHAR* BlockedTokens[] = { TEXT("admin"), TEXT("moderator"), TEXT("synod_gm"), TEXT("test_exploit") };
	for (const TCHAR* Token : BlockedTokens)
	{
		if (Lower.Contains(Token))
		{
			OutReason = TEXT("Название цеха отклонено цензурой реестра Синода");
			return false;
		}
	}

	OutReason.Reset();
	return true;
}

UHoeSocialEconomyComponent* AHoeRegionEconomyManager::FindPlayerByCallsign(const FString& TargetCallsign) const
{
	UWorld* World = GetWorld();
	if (!World || TargetCallsign.IsEmpty())
	{
		return nullptr;
	}

	for (TActorIterator<APawn> It(World); It; ++It)
	{
		if (UHoeSocialEconomyComponent* Econ = It->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			if (Econ->GetCallsign() == TargetCallsign)
			{
				return Econ;
			}
		}
	}
	return nullptr;
}

UHoeSocialEconomyComponent* AHoeRegionEconomyManager::FindAnotherPlayer(const UHoeSocialEconomyComponent* SenderEcon) const
{
	UWorld* World = GetWorld();
	if (!World || !SenderEcon)
	{
		return nullptr;
	}

	for (TActorIterator<APawn> It(World); It; ++It)
	{
		if (UHoeSocialEconomyComponent* Econ = It->FindComponentByClass<UHoeSocialEconomyComponent>())
		{
			if (Econ != SenderEcon && !Econ->GetCallsign().IsEmpty())
			{
				return Econ;
			}
		}
	}
	return nullptr;
}

float AHoeRegionEconomyManager::ComputeTransitDelaySeconds(bool bRailParcel) const
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	float Delay = bRailParcel ? S.RailParcelDelaySeconds : S.TelegraphWireDelaySeconds;

	UWorld* World = GetWorld();
	if (World)
	{
		// Погода Резонанса удлиняет доставку в Тревогу и Явь (помехи на проводе и риск на перегоне, docs/04 §9, §11).
		if (const AHoeWeatherDirector* Weather = Cast<AHoeWeatherDirector>(UGameplayStatics::GetActorOfClass(World, AHoeWeatherDirector::StaticClass())))
		{
			if (Weather->GetState() == EHoeResonanceState::Alarm)
			{
				Delay *= 1.4f;
			}
			else if (Weather->GetState() == EHoeResonanceState::Manifest)
			{
				Delay *= 1.8f;
			}
		}

		// Положение Вечного Состава: у перрона погрузка экспрессом (-25%), на стоп-кране в бору дольше (+25%).
		if (bRailParcel)
		{
			if (const AHoeTrainSegment* Train = Cast<AHoeTrainSegment>(UGameplayStatics::GetActorOfClass(World, AHoeTrainSegment::StaticClass())))
			{
				if (Train->GetTrainState() == EHoeTrainState::Docked)
				{
					Delay *= 0.75f;
				}
				else if (Train->GetTrainState() == EHoeTrainState::Halted)
				{
					Delay *= 1.25f;
				}
			}
		}
	}

	return FMath::Max(1.0f, Delay);
}

bool AHoeRegionEconomyManager::TryBuyOrReclaimLot(APawn* BuyerPawn, FString& OutMessage)
{
	if (!HasAuthority() || !BuyerPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* BuyerEcon = BuyerPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* BuyerInv = BuyerPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!BuyerEcon || !BuyerInv)
	{
		return false;
	}

	if (AuctionLots.Num() == 0)
	{
		OutMessage = TEXT("Аукцион «Пепельный бор»: витрина пуста — выстави свой лот (режим H -> E)");
		return false;
	}

	const int32 Idx = BuyerEcon->GetSelectedIndex() % AuctionLots.Num();
	const FHoeAuctionLot Lot = AuctionLots[Idx];

	// Собственный лот: снятие с торгов без комиссии и без самовыкупа (анти-эксплойт).
	if (Lot.SellerCallsign == BuyerEcon->GetCallsign())
	{
		AuctionLots.RemoveAt(Idx);
		BuyerInv->AddItem(Lot.ItemId, Lot.Count);

		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] AUCTION_RECLAIM | Owner=%s | Lot=#%d | Item=%s x%d"),
			TxId, *BuyerEcon->GetCallsign(), Lot.LotId, *Lot.ItemId.ToString(), Lot.Count);

		OutMessage = FString::Printf(TEXT("Аукцион: снят собственный лот #%d «%s» ×%d (возвращён в сумку)"),
			Lot.LotId, *Lot.ItemDisplayName, Lot.Count);
		return true;
	}

	if (!BuyerEcon->TrySpendWheels(Lot.PriceWheels, TEXT("Покупка лота аукциона")))
	{
		OutMessage = FString::Printf(TEXT("Аукцион: нужно %d колёс для лота #%d «%s» (у тебя %d — сдай контракт или нажми C)"),
			Lot.PriceWheels, Lot.LotId, *Lot.ItemDisplayName, BuyerEcon->GetWheels());
		return false;
	}

	// Атомарно удаляем лот ДО выдачи предмета покупателю и расчёта выручки (docs/05 §10).
	AuctionLots.RemoveAt(Idx);
	BuyerInv->AddItem(Lot.ItemId, Lot.Count);

	const int32 TaxPct = FMath::Clamp(UHoeCombatSettings::Get().AuctionTaxPct, 0, 50);
	const int32 TaxWheels = FMath::Max(1, FMath::RoundToInt(static_cast<float>(Lot.PriceWheels * TaxPct) / 100.0f));
	const int32 SellerNet = FMath::Max(0, Lot.PriceWheels - TaxWheels);

	if (!Lot.bStationSupply)
	{
		if (UHoeSocialEconomyComponent* SellerEcon = FindPlayerByCallsign(Lot.SellerCallsign))
		{
			FHoeMailMessage PayoutMail;
			PayoutMail.MailId = NextMailId++;
			PayoutMail.Kind = EHoeMailKind::TelegraphWire;
			PayoutMail.SenderCallsign = TEXT("Биржа Бор-Пассажа");
			PayoutMail.Subject = FString::Printf(TEXT("Выручка за лот #%d «%s» (налог Синода %d к.)"),
				Lot.LotId, *Lot.ItemDisplayName, TaxWheels);
			PayoutMail.AttachedWheels = SellerNet;
			PayoutMail.RemainingTransitSeconds = ComputeTransitDelaySeconds(false);
			PayoutMail.bDelivered = false;
			SellerEcon->EnqueueIncomingMail(PayoutMail);
		}
	}

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log,
		TEXT("[ECON TX #%d] AUCTION_BUY | Region=%s | Buyer=%s | Seller=%s | Item=%s x%d | Gross=%d | Tax=%d | Net=%d"),
		TxId, *Lot.RegionId.ToString(), *BuyerEcon->GetCallsign(), *Lot.SellerCallsign,
		*Lot.ItemId.ToString(), Lot.Count, Lot.PriceWheels, TaxWheels, SellerNet);

	if (UHoeMetricsLogger* Metrics = BuyerPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("AUCTION_BUY"), -Lot.PriceWheels);
	}

	OutMessage = FString::Printf(
		TEXT("Аукцион «Пепельный бор»: куплено «%s» ×%d у %s за %d колёс (остаток %d к.)"),
		*Lot.ItemDisplayName, Lot.Count, *Lot.SellerCallsign, Lot.PriceWheels, BuyerEcon->GetWheels());
	return true;
}

bool AHoeRegionEconomyManager::TryListPlayerItem(APawn* SellerPawn, FString& OutMessage)
{
	if (!HasAuthority() || !SellerPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* SellerEcon = SellerPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* SellerInv = SellerPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!SellerEcon || !SellerInv)
	{
		return false;
	}

	if (AuctionLots.Num() >= 32)
	{
		OutMessage = TEXT("Аукцион «Пепельный бор»: доска котировок заполнена (32/32 лотов)");
		return false;
	}

	FName ItemId = NAME_None;
	int32 Count = 0;
	FString DisplayName;
	int32 PriceWheels = 0;
	if (!SellerEcon->PickContributableItem(SellerInv, ItemId, Count, DisplayName, PriceWheels))
	{
		OutMessage = TEXT("Аукцион: нет предмета или сырья для выставления (скрафть предмет или нажми C)");
		return false;
	}

	if (!SellerInv->TryConsume(ItemId, Count))
	{
		OutMessage = TEXT("Аукцион: не удалось списать предмет из сумки");
		return false;
	}

	FHoeAuctionLot NewLot;
	NewLot.LotId = NextLotId++;
	NewLot.RegionId = TEXT("AshPine");
	NewLot.SellerCallsign = SellerEcon->GetCallsign();
	NewLot.ItemId = ItemId;
	NewLot.ItemDisplayName = DisplayName;
	NewLot.Count = Count;
	NewLot.PriceWheels = PriceWheels;
	NewLot.bStationSupply = false;
	AuctionLots.Add(NewLot);

	SellerEcon->SetSelectedIndex(AuctionLots.Num() - 1);

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log,
		TEXT("[ECON TX #%d] AUCTION_LIST | Region=AshPine | Seller=%s | Lot=#%d | Item=%s x%d | Price=%d"),
		TxId, *SellerEcon->GetCallsign(), NewLot.LotId, *ItemId.ToString(), Count, PriceWheels);

	if (UHoeMetricsLogger* Metrics = SellerPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("AUCTION_LIST"), 0);
	}

	OutMessage = FString::Printf(
		TEXT("Аукцион «Пепельный бор»: выставлен лот #%d «%s» ×%d за %d колёс (налог Синода при продаже %d%%)"),
		NewLot.LotId, *DisplayName, Count, PriceWheels, UHoeCombatSettings::Get().AuctionTaxPct);
	return true;
}

bool AHoeRegionEconomyManager::TryJoinOrFoundGuild(APawn* ActorPawn, FString& OutMessage)
{
	if (!HasAuthority() || !ActorPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = ActorPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!Econ)
	{
		return false;
	}

	if (Econ->GetGuildId() > 0)
	{
		OutMessage = FString::Printf(TEXT("Ты уже состоишь в цехе «%s»"), *Econ->GetGuildName());
		return true;
	}

	// В мультиплеере второй и следующие игроки вступают в открытый региональный цех и делят общий склад.
	if (Guilds.Num() > 0)
	{
		FHoeGuildRecord& Existing = Guilds[0];
		++Existing.MemberCount;
		Econ->SetGuildMembership(Existing.GuildId, Existing.GuildName);

		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_JOIN | Player=%s | Guild=%s (#%d) | Members=%d"),
			TxId, *Econ->GetCallsign(), *Existing.GuildName, Existing.GuildId, Existing.MemberCount);

		OutMessage = FString::Printf(TEXT("Цех: ты принят в «%s» (участников: %d, склад ячеек: %d)"),
			*Existing.GuildName, Existing.MemberCount, Existing.Storage.Num());
		return true;
	}

	const FString ProposedName = TEXT("Цех Пепельного Бора");
	FString ModerationError;
	if (!ValidateGuildName(ProposedName, ModerationError))
	{
		OutMessage = ModerationError;
		return false;
	}

	const int32 CreationFee = UHoeCombatSettings::Get().GuildCreationCostWheels;
	if (!Econ->TrySpendWheels(CreationFee, TEXT("Пошлина учреждения цеха")))
	{
		OutMessage = FString::Printf(TEXT("Цех: нужна пошлина %d колёс на регистрацию подворья (у тебя %d)"),
			CreationFee, Econ->GetWheels());
		return false;
	}

	FHoeGuildRecord NewGuild;
	NewGuild.GuildId = NextGuildId++;
	NewGuild.GuildName = ProposedName;
	NewGuild.FounderCallsign = Econ->GetCallsign();
	NewGuild.MemberCount = 1;
	NewGuild.TreasuryWheels = 0;

	// Стартовый цеховой паёк на общем складе подворья (docs/04 §10-11: создание + склад).
	FHoeItemStack StarterBrass;
	StarterBrass.Id = FHoeCraftLibrary::BrassId();
	StarterBrass.Count = 2;
	NewGuild.Storage.Add(StarterBrass);

	Guilds.Add(NewGuild);
	Econ->SetGuildMembership(NewGuild.GuildId, NewGuild.GuildName);

	if (UHoeFactionComponent* Factions = ActorPawn->FindComponentByClass<UHoeFactionComponent>())
	{
		Factions->AddRep(UHoeFactionComponent::TinkersFactionId, 2);
	}

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_FOUND | Founder=%s | Guild=%s (#%d) | Fee=%d"),
		TxId, *Econ->GetCallsign(), *NewGuild.GuildName, NewGuild.GuildId, CreationFee);

	if (UHoeMetricsLogger* Metrics = ActorPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("GUILD_FOUND"), -CreationFee);
	}

	OutMessage = FString::Printf(
		TEXT("Учреждён «%s» (-%d колёс пошлины, Жестянщики +2)! Склад открыт: H — вклад, E — выдача"),
		*NewGuild.GuildName, CreationFee);
	return true;
}

bool AHoeRegionEconomyManager::TryUpgradeGuildPlatform(APawn* MemberPawn, FString& OutMessage)
{
	if (!HasAuthority() || !MemberPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = MemberPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (!Econ)
	{
		return false;
	}

	if (Econ->GetGuildId() <= 0)
	{
		return TryJoinOrFoundGuild(MemberPawn, OutMessage);
	}

	FHoeGuildRecord* Guild = FindGuildByIdMutable(Econ->GetGuildId());
	if (!Guild)
	{
		OutMessage = TEXT("Цех не найден в реестре региона");
		return false;
	}

	if (Guild->PlatformTier >= 3)
	{
		OutMessage = FString::Printf(TEXT("Платформа цеха «%s» уже на высшем Тире III (паёк 3 латуни, престиж макс.)"), *Guild->GuildName);
		return true;
	}

	const int32 UpgradeCost = 25 * Guild->PlatformTier;
	if (!Econ->TrySpendWheels(UpgradeCost, TEXT("GuildPlatformUpgrade")))
	{
		OutMessage = FString::Printf(TEXT("Цеховая платформа: для Тира %d нужно %d колёс (у тебя %d)"),
			Guild->PlatformTier + 1, UpgradeCost, Econ->GetWheels());
		return false;
	}

	Guild->TreasuryWheels += UpgradeCost;
	++Guild->PlatformTier;

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_PLATFORM_UPGRADE | Player=%s | Guild=%s | NewTier=%d | Cost=%d"),
		TxId, *Econ->GetCallsign(), *Guild->GuildName, Guild->PlatformTier, UpgradeCost);

	if (UHoeMetricsLogger* Metrics = MemberPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("GUILD_PLATFORM_UPGRADE"), -UpgradeCost);
	}

	OutMessage = FString::Printf(
		TEXT("[ЦЕХОВАЯ ПЛАТФОРМА VWS] «%s» модернизирована до Тира %d/3 (−%d колёс в казну, паёк проката увеличен!)"),
		*Guild->GuildName, Guild->PlatformTier, UpgradeCost);
	return true;
}

bool AHoeRegionEconomyManager::TryGuildDeposit(APawn* MemberPawn, FString& OutMessage)
{
	if (!HasAuthority() || !MemberPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = MemberPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* Inv = MemberPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!Econ || !Inv)
	{
		return false;
	}

	if (Econ->GetGuildId() <= 0)
	{
		OutMessage = TEXT("Склад цеха: сначала учреди или вступи в цех (переключи H в «Покупка / Выдача» и нажми E)");
		return false;
	}

	FHoeGuildRecord* Guild = FindGuildByIdMutable(Econ->GetGuildId());
	if (!Guild)
	{
		return false;
	}

	FName ItemId = NAME_None;
	int32 Count = 0;
	FString DisplayName;
	int32 UnusedPrice = 0;

	if (Econ->PickContributableItem(Inv, ItemId, Count, DisplayName, UnusedPrice))
	{
		const int32 MaxStacks = FMath::Max(4, UHoeCombatSettings::Get().GuildStorageMaxStacks);
		bool bExistingStack = false;
		for (const FHoeItemStack& S : Guild->Storage)
		{
			if (S.Id == ItemId)
			{
				bExistingStack = true;
				break;
			}
		}

		if (!bExistingStack && Guild->Storage.Num() >= MaxStacks)
		{
			OutMessage = FString::Printf(TEXT("Склад цеха «%s» полон (%d/%d ячеек)"),
				*Guild->GuildName, Guild->Storage.Num(), MaxStacks);
			return false;
		}

		if (!Inv->TryConsume(ItemId, Count))
		{
			return false;
		}

		bool bMerged = false;
		for (FHoeItemStack& S : Guild->Storage)
		{
			if (S.Id == ItemId)
			{
				S.Count += Count;
				bMerged = true;
				break;
			}
		}
		if (!bMerged)
		{
			FHoeItemStack NewStack;
			NewStack.Id = ItemId;
			NewStack.Count = Count;
			Guild->Storage.Add(NewStack);
		}

		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_DEPOSIT_ITEM | Member=%s | Guild=%s | Item=%s x%d"),
			TxId, *Econ->GetCallsign(), *Guild->GuildName, *ItemId.ToString(), Count);

		if (UHoeMetricsLogger* Metrics = MemberPawn->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogEconomyEvent(TEXT("GUILD_DEPOSIT"), 0);
		}

		OutMessage = FString::Printf(TEXT("Склад «%s»: вложено «%s» ×%d (всего ячеек склада: %d)"),
			*Guild->GuildName, *DisplayName, Count, Guild->Storage.Num());
		return true;
	}

	// Если в сумке пусто, но есть монеты — взнос 10 колёс в общую казну цеха.
	constexpr int32 TreasuryContribution = 10;
	if (Econ->TrySpendWheels(TreasuryContribution, TEXT("Взнос в казну цеха")))
	{
		Guild->TreasuryWheels += TreasuryContribution;

		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_DEPOSIT_WHEELS | Member=%s | Guild=%s | Amount=%d | Treasury=%d"),
			TxId, *Econ->GetCallsign(), *Guild->GuildName, TreasuryContribution, Guild->TreasuryWheels);

		OutMessage = FString::Printf(TEXT("Казна «%s»: внесено +%d колёс (всего в казне %d к.)"),
			*Guild->GuildName, TreasuryContribution, Guild->TreasuryWheels);
		return true;
	}

	OutMessage = TEXT("Склад цеха: нет предметов или колёс для вклада (нажми C или скрафть изделие)");
	return false;
}

bool AHoeRegionEconomyManager::TryGuildWithdraw(APawn* MemberPawn, FString& OutMessage)
{
	if (!HasAuthority() || !MemberPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = MemberPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* Inv = MemberPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!Econ || !Inv)
	{
		return false;
	}

	// Если игрок ещё не в цехе — E в режиме «Покупка / Выдача» сразу учреждает или принимает в цех.
	if (Econ->GetGuildId() <= 0)
	{
		return TryJoinOrFoundGuild(MemberPawn, OutMessage);
	}

	FHoeGuildRecord* Guild = FindGuildByIdMutable(Econ->GetGuildId());
	if (!Guild)
	{
		return false;
	}

	if (Guild->Storage.Num() == 0)
	{
		OutMessage = FString::Printf(TEXT("Склад «%s» пуст (казна %d колёс) — переключи H для вклада предметов"),
			*Guild->GuildName, Guild->TreasuryWheels);
		return false;
	}

	const int32 SlotIdx = Econ->GetSelectedIndex() % Guild->Storage.Num();
	const FName ItemId = Guild->Storage[SlotIdx].Id;
	const FString ItemName = ResolveItemDisplayName(ItemId);

	// Списываем со склада ДО выдачи игроку (защита от дюпа, docs/05 §10).
	Guild->Storage[SlotIdx].Count -= 1;
	const int32 LeftInSlot = Guild->Storage[SlotIdx].Count;
	if (LeftInSlot <= 0)
	{
		Guild->Storage.RemoveAt(SlotIdx);
	}

	Inv->AddItem(ItemId, 1);

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] GUILD_WITHDRAW | Member=%s | Guild=%s | Item=%s x1"),
		TxId, *Econ->GetCallsign(), *Guild->GuildName, *ItemId.ToString());

	if (UHoeMetricsLogger* Metrics = MemberPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("GUILD_WITHDRAW"), 0);
	}

	OutMessage = FString::Printf(TEXT("Склад «%s»: выдано «%s» ×1 (остаток стопки: %d)"),
		*Guild->GuildName, *ItemName, FMath::Max(0, LeftInSlot));
	return true;
}

bool AHoeRegionEconomyManager::TrySendRailParcel(APawn* SenderPawn, FString& OutMessage)
{
	if (!HasAuthority() || !SenderPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* SenderEcon = SenderPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* SenderInv = SenderPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!SenderEcon || !SenderInv)
	{
		return false;
	}

	FName ItemId = NAME_None;
	int32 Count = 0;
	FString DisplayName;
	int32 SuggestedPrice = 0;
	if (!SenderEcon->PickContributableItem(SenderInv, ItemId, Count, DisplayName, SuggestedPrice))
	{
		OutMessage = TEXT("Почта-телеграф: нет предмета или сырья для рельсовой посылки (нажми C или скрафть предмет)");
		return false;
	}

	const int32 Postage = UHoeCombatSettings::Get().TelegraphPostageWheels;
	if (!SenderEcon->TrySpendWheels(Postage, TEXT("Тариф почты-телеграфа")))
	{
		OutMessage = FString::Printf(TEXT("Почта-телеграф: нужен сбор %d колёс за провоз по колее (у тебя %d)"),
			Postage, SenderEcon->GetWheels());
		return false;
	}

	if (!SenderInv->TryConsume(ItemId, Count))
	{
		SenderEcon->AddWheels(Postage, TEXT("Возврат тарифа почты"));
		OutMessage = TEXT("Почта-телеграф: не удалось упаковать предмет");
		return false;
	}

	const float TransitSec = ComputeTransitDelaySeconds(true);
	UHoeSocialEconomyComponent* OtherRecipient = FindAnotherPlayer(SenderEcon);

	if (OtherRecipient)
	{
		FHoeMailMessage Parcel;
		Parcel.MailId = NextMailId++;
		Parcel.Kind = EHoeMailKind::RailParcel;
		Parcel.SenderCallsign = SenderEcon->GetCallsign();
		Parcel.Subject = FString::Printf(TEXT("Рельсовая посылка от %s: «%s» ×%d"),
			*SenderEcon->GetCallsign(), *DisplayName, Count);
		Parcel.AttachedItemId = ItemId;
		Parcel.AttachedItemName = DisplayName;
		Parcel.AttachedItemCount = Count;
		Parcel.AttachedWheels = 0;
		Parcel.RemainingTransitSeconds = TransitSec;
		Parcel.bDelivered = false;
		OtherRecipient->EnqueueIncomingMail(Parcel);

		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log,
			TEXT("[ECON TX #%d] MAIL_PARCEL_P2P | From=%s | To=%s | Item=%s x%d | Postage=%d | Transit=%.1fs"),
			TxId, *SenderEcon->GetCallsign(), *OtherRecipient->GetCallsign(), *ItemId.ToString(), Count, Postage, TransitSec);

		if (UHoeMetricsLogger* Metrics = SenderPawn->FindComponentByClass<UHoeMetricsLogger>())
		{
			Metrics->LogEconomyEvent(TEXT("MAIL_SEND"), -Postage);
		}

		OutMessage = FString::Printf(
			TEXT("Почта-телеграф: посылка «%s» ×%d ушла по рельсам адресату %s (-%d к., время пути %.0f с)"),
			*DisplayName, Count, *OtherRecipient->GetCallsign(), Postage, TransitSec);
		return true;
	}

	// Соло-режим PIE: живая жила / капсула среза уходит курьерской поставкой скоропорта (docs/04 §9) с оплатой в колёсах,
	// а обычные изделия пересылаются опечатанным ящиком на станционный ящик игрока по колее Бор-Пассажа.
	const bool bPerishableVein = (ItemId == FHoeCraftLibrary::VeinId() || ItemId == FName(TEXT("CryoVeinPhial")));

	FHoeMailMessage SelfParcel;
	SelfParcel.MailId = NextMailId++;
	SelfParcel.Kind = EHoeMailKind::RailParcel;
	SelfParcel.RemainingTransitSeconds = TransitSec;
	SelfParcel.bDelivered = false;

	if (bPerishableVein)
	{
		SelfParcel.SenderCallsign = TEXT("Интендант Бор-Пассажа");
		SelfParcel.Subject = FString::Printf(TEXT("Курьерский расчёт за свежий срез «%s»"), *DisplayName);
		SelfParcel.AttachedWheels = SuggestedPrice;
	}
	else
	{
		SelfParcel.SenderCallsign = SenderEcon->GetCallsign();
		SelfParcel.Subject = FString::Printf(TEXT("Полевая пересылка по колее: «%s» ×%d"), *DisplayName, Count);
		SelfParcel.AttachedItemId = ItemId;
		SelfParcel.AttachedItemName = DisplayName;
		SelfParcel.AttachedItemCount = Count;
	}

	SenderEcon->EnqueueIncomingMail(SelfParcel);

	const int32 TxId = ++NextTransactionId;
	UE_LOG(LogHoeEconomy, Log,
		TEXT("[ECON TX #%d] MAIL_PARCEL_RAIL | Sender=%s | Perishable=%d | Item=%s x%d | Postage=%d | Transit=%.1fs"),
		TxId, *SenderEcon->GetCallsign(), bPerishableVein ? 1 : 0, *ItemId.ToString(), Count, Postage, TransitSec);

	if (UHoeMetricsLogger* Metrics = SenderPawn->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->LogEconomyEvent(TEXT("MAIL_SEND"), -Postage);
	}

	OutMessage = bPerishableVein
		? FString::Printf(TEXT("Почта-телеграф: скоропорт «%s» отправлен рельсовым курьером (-%d к.) — расчёт %d к. прибудет через %.0f с"),
			*DisplayName, Postage, SuggestedPrice, TransitSec)
		: FString::Printf(TEXT("Почта-телеграф: ящик «%s» ×%d отправлен по колее Бор-Пассажа (-%d к., в пути %.0f с)"),
			*DisplayName, Count, Postage, TransitSec);
	return true;
}

bool AHoeRegionEconomyManager::TryClaimPlayerMail(APawn* RecipientPawn, FString& OutMessage)
{
	if (!HasAuthority() || !RecipientPawn)
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = RecipientPawn->FindComponentByClass<UHoeSocialEconomyComponent>();
	UHoeInventoryComponent* Inv = RecipientPawn->FindComponentByClass<UHoeInventoryComponent>();
	if (!Econ || !Inv)
	{
		return false;
	}

	int32 ClaimedWheels = 0;
	int32 ClaimedItems = 0;
	const int32 ClaimedCount = Econ->ClaimReadyMail(Inv, ClaimedWheels, ClaimedItems, OutMessage);
	if (ClaimedCount > 0)
	{
		const int32 TxId = ++NextTransactionId;
		UE_LOG(LogHoeEconomy, Log, TEXT("[ECON TX #%d] MAIL_CLAIM | Recipient=%s | Count=%d | Wheels=+%d | Items=+%d"),
			TxId, *Econ->GetCallsign(), ClaimedCount, ClaimedWheels, ClaimedItems);
		return true;
	}

	const int32 InTransit = Econ->GetInTransitMailCount();
	if (InTransit > 0)
	{
		OutMessage = FString::Printf(
			TEXT("Почта-телеграф: отправлений в пути по рельсам: %d (ближайшее прибудет через ~%.0f с)"),
			InTransit, Econ->GetMinRemainingTransitSeconds());
		return false;
	}

	OutMessage = TEXT("Почта-телеграф: ящик пуст (переключи H в «Отправить» и нажми E для отправки посылки по колее)");
	return false;
}

FString AHoeRegionEconomyManager::BuildShowcaseSummaryFor(const UHoeSocialEconomyComponent* PlayerEcon) const
{
	if (!PlayerEcon)
	{
		return TEXT("Экономика региона не инициализирована");
	}

	FString AuctionPart = TEXT("Аукцион: пусто");
	if (AuctionLots.Num() > 0)
	{
		const int32 LotIdx = PlayerEcon->GetSelectedIndex() % AuctionLots.Num();
		const FHoeAuctionLot& Lot = AuctionLots[LotIdx];
		AuctionPart = FString::Printf(TEXT("Аукцион [%d/%d]: #%d «%s» ×%d — %d к. (%s)"),
			LotIdx + 1, AuctionLots.Num(), Lot.LotId, *Lot.ItemDisplayName, Lot.Count, Lot.PriceWheels, *Lot.SellerCallsign);
	}

	FString GuildPart = TEXT("Цех: не вступил");
	if (const FHoeGuildRecord* Guild = FindGuildById(PlayerEcon->GetGuildId()))
	{
		if (Guild->Storage.Num() > 0)
		{
			const int32 SlotIdx = PlayerEcon->GetSelectedIndex() % Guild->Storage.Num();
			const FHoeItemStack& S = Guild->Storage[SlotIdx];
			GuildPart = FString::Printf(TEXT("Склад «%s» [%d/%d]: %s ×%d (казна %d к.)"),
				*Guild->GuildName, SlotIdx + 1, Guild->Storage.Num(), *ResolveItemDisplayName(S.Id), S.Count, Guild->TreasuryWheels);
		}
		else
		{
			GuildPart = FString::Printf(TEXT("Склад «%s»: пусто (казна %d к.)"), *Guild->GuildName, Guild->TreasuryWheels);
		}
	}

	return FString::Printf(TEXT("[Витрина P] %s | %s"), *AuctionPart, *GuildPart);
}

void AHoeRegionEconomyManager::GetCountersSnapshot(
	int32& OutNextLotId,
	int32& OutNextGuildId,
	int32& OutNextMailId,
	int32& OutNextTxId) const
{
	OutNextLotId = NextLotId;
	OutNextGuildId = NextGuildId;
	OutNextMailId = NextMailId;
	OutNextTxId = NextTransactionId;
}

void AHoeRegionEconomyManager::RestoreRegionSnapshot(
	const TArray<FHoeAuctionLot>& InLots,
	const TArray<FHoeGuildRecord>& InGuilds,
	int32 InNextLotId,
	int32 InNextGuildId,
	int32 InNextMailId,
	int32 InNextTxId)
{
	if (!HasAuthority())
	{
		return;
	}

	AuctionLots = InLots;
	Guilds = InGuilds;
	NextLotId = FMath::Max(1, InNextLotId);
	NextGuildId = FMath::Max(1, InNextGuildId);
	NextMailId = FMath::Max(1, InNextMailId);
	NextTransactionId = FMath::Max(1000, InNextTxId);

	for (const FHoeAuctionLot& Lot : AuctionLots)
	{
		NextLotId = FMath::Max(NextLotId, Lot.LotId + 1);
	}
	for (const FHoeGuildRecord& G : Guilds)
	{
		NextGuildId = FMath::Max(NextGuildId, G.GuildId + 1);
	}
}
