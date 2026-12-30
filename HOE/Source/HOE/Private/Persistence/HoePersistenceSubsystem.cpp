#include "Persistence/HoePersistenceSubsystem.h"
#include "LiveOps/HoeSeasonSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeCombatComponent.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeInventoryComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "Components/HoeMetricsLogger.h"
#include "Components/HoeResonanceToolComponent.h"
#include "Components/HoeTaintComponent.h"
#include "Economy/HoeEconomyTypes.h"
#include "Economy/HoeRegionEconomyManager.h"
#include "Economy/HoeSocialEconomyComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "Story/HoeStoryComponent.h"
#include "Train/HoeVwsCompartmentComponent.h"
#include "Transport/HoeMount.h"
#include "World/HoeBiomeManager.h"
#include "Zone/HoeShardSubsystem.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoePersistence, Log, All);

bool UHoePersistenceSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	if (!World)
	{
		return false;
	}
	return World->WorldType == EWorldType::Game
		|| World->WorldType == EWorldType::PIE;
}

void UHoePersistenceSubsystem::Deinitialize()
{
	if (UHoeCombatSettings::Get().bEnableAutoPersistence)
	{
		SaveAllActiveSnapshots(TEXT("WorldDeinitialize"));
	}
	Super::Deinitialize();
}

FString UHoePersistenceSubsystem::GetPersistenceRootDir()
{
	const FString Dir = FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("Persistence"));
	IFileManager::Get().MakeDirectory(*Dir, true);
	return Dir;
}

FString UHoePersistenceSubsystem::GetCharacterFilePath(const FString& SlotSlug)
{
	const FString CharDir = FPaths::Combine(GetPersistenceRootDir(), TEXT("characters"));
	IFileManager::Get().MakeDirectory(*CharDir, true);
	const FString SafeSlug = SlotSlug.IsEmpty() ? TEXT("Resonator_1") : SlotSlug;
	return FPaths::Combine(CharDir, FString::Printf(TEXT("%s.json"), *SafeSlug));
}

FString UHoePersistenceSubsystem::GetRegionFilePath()
{
	return FPaths::Combine(GetPersistenceRootDir(), TEXT("region_ashwood.json"));
}

bool UHoePersistenceSubsystem::ReadGuildReservations(const FString& CurrentSlot,
	TMultiMap<int32, FString>& OutProfiles, bool& bAlreadyMember)
{
	bAlreadyMember = false;
	OutProfiles.Reset();
	const FString Directory = FPaths::Combine(GetPersistenceRootDir(), TEXT("characters"));
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *Directory, TEXT("json"));
	for (const FString& File : Files)
	{
		FString Json;
		TSharedPtr<FJsonObject> Root;
		if (!FFileHelper::LoadFileToString(Json, *FPaths::Combine(Directory, File))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root.IsValid())
		{
			return false;
		}
		const TSharedPtr<FJsonObject>* Economy = nullptr;
		if (!Root->TryGetObjectField(TEXT("economy"), Economy) || !Economy || !Economy->IsValid())
		{
			continue;
		}
		int32 Id = 0;
		FString Name;
		(*Economy)->TryGetNumberField(TEXT("guild_id"), Id);
		(*Economy)->TryGetStringField(TEXT("guild_name"), Name);
		if (Id > 0 || !Name.IsEmpty())
		{
			OutProfiles.Add(Id, Name);
			bAlreadyMember |= FPaths::GetBaseFilename(File).Equals(CurrentSlot, ESearchCase::IgnoreCase);
		}
	}
	return true;
}

void UHoePersistenceSubsystem::PostSnapshotToBackendAsync(const FString& EndpointSuffix, const FString& JsonPayload) const
{
	FString BaseUrl = UHoeCombatSettings::Get().PersistenceServerUrl;
	BaseUrl.TrimStartAndEndInline();
	if (BaseUrl.IsEmpty() || JsonPayload.IsEmpty())
	{
		return;
	}

	while (BaseUrl.EndsWith(TEXT("/")))
	{
		BaseUrl.LeftChopInline(1);
	}

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(BaseUrl + EndpointSuffix);
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json; charset=utf-8"));
	Req->SetContentAsString(JsonPayload);
	Req->ProcessRequest();
}

TSharedPtr<FJsonObject> UHoePersistenceSubsystem::BuildCharacterSnapshotObject(const AHoeCharacter* Character, const TCHAR* Reason, FString* OutSlotSlug)
{
	if (!Character || !Character->HasAuthority())
	{
		return nullptr;
	}

	UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (Econ)
	{
		Econ->EnsureWorldCallsignAssigned();
	}

	const FString SlotSlug = Econ ? Econ->GetSlotSlug() : TEXT("Resonator_1");
	const UHoeInventoryComponent* Inv = Character->FindComponentByClass<UHoeInventoryComponent>();
	const UHoeTaintComponent* Taint = Character->FindComponentByClass<UHoeTaintComponent>();
	const UHoeFactionComponent* Factions = Character->FindComponentByClass<UHoeFactionComponent>();
	const UHoeResonanceToolComponent* ResTools = Character->FindComponentByClass<UHoeResonanceToolComponent>();
	const UHoeMasteryComponent* Mastery = Character->FindComponentByClass<UHoeMasteryComponent>();
	const UHoePvpTerritoryComponent* Pvp = Character->FindComponentByClass<UHoePvpTerritoryComponent>();

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schema"), TEXT("hoe_character_v1"));
	Root->SetStringField(TEXT("saved_utc"), FDateTime::UtcNow().ToIso8601());
	Root->SetStringField(TEXT("reason"), Reason ? Reason : TEXT("Auto"));
	Root->SetStringField(TEXT("slot_slug"), SlotSlug);
	Root->SetStringField(TEXT("callsign"), Econ ? Econ->GetCallsign() : SlotSlug);
	Root->SetNumberField(TEXT("taint"), Taint ? Taint->GetTaint() : 0);
	Root->SetBoolField(TEXT("echo_path_active"), Taint ? Taint->IsEchoPathActive() : false);
	Root->SetNumberField(TEXT("active_tool"), ResTools ? static_cast<int32>(ResTools->GetActiveTool()) : 0);

	// Мастерство (спринт 20, F3.2): 12 профессий × 100 тиров и 3 слота техник
	if (Mastery)
	{
		TArray<TSharedPtr<FJsonValue>> ProfXpArr;
		for (int32 XpVal : Mastery->GetXpSnapshot())
		{
			ProfXpArr.Add(MakeShared<FJsonValueNumber>(XpVal));
		}
		Root->SetArrayField(TEXT("mastery_xp"), ProfXpArr);

		TArray<TSharedPtr<FJsonValue>> TechArr;
		for (EHoeMasteryTechnique Tech : Mastery->GetEquippedSnapshot())
		{
			TechArr.Add(MakeShared<FJsonValueNumber>(static_cast<int32>(Tech)));
		}
		Root->SetArrayField(TEXT("mastery_techniques"), TechArr);
	}

	// Территориальный статус PvP и страховка экспедиции (спринт 21, F3.3)
	if (Pvp)
	{
		Root->SetBoolField(TEXT("pvp_flagged"), Pvp->IsPvpFlagged());
		Root->SetBoolField(TEXT("pvp_insured"), Pvp->IsExpeditionInsured());
		Root->SetStringField(TEXT("pvp_protected_item"), Pvp->GetProtectedNodeItemId().ToString());
		Root->SetNumberField(TEXT("pvp_blood_bounty"), Pvp->GetBloodBountyWheels());
	}

	// 1. Инвентарь и вживлённые импланты
	if (Inv)
	{
		Root->SetStringField(TEXT("selected_recipe_id"), Inv->GetSelectedRecipeId().ToString());
		TArray<TSharedPtr<FJsonValue>> ItemsArr;
		for (const FHoeItemStack& Stack : Inv->GetItemsSnapshot())
		{
			if (!Stack.Id.IsNone() && Stack.Count > 0)
			{
				TSharedRef<FJsonObject> StackObj = MakeShared<FJsonObject>();
				StackObj->SetStringField(TEXT("id"), Stack.Id.ToString());
				StackObj->SetNumberField(TEXT("count"), Stack.Count);
				ItemsArr.Add(MakeShared<FJsonValueObject>(StackObj));
			}
		}
		Root->SetArrayField(TEXT("items"), ItemsArr);

		// Экипировка, ношеные вещи и импланты в теле (docs/42). Пустое место тоже пишется: номер места это номер в списке.
		const auto WriteGear = [](const TArray<FHoeGear>& List)
		{
			TArray<TSharedPtr<FJsonValue>> Out;
			for (const FHoeGear& Gear : List)
			{
				TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
				Obj->SetStringField(TEXT("id"), Gear.IsEmpty() ? FString() : Gear.Id.ToString());
				Obj->SetNumberField(TEXT("wear"), Gear.Wear);
				Out.Add(MakeShared<FJsonValueObject>(Obj));
			}
			return Out;
		};
		const FHoeGearSnapshot Gear = Inv->GetGearSnapshot();
		TSharedRef<FJsonObject> GearObj = MakeShared<FJsonObject>();
		GearObj->SetArrayField(TEXT("worn"), WriteGear(Gear.Worn));
		GearObj->SetArrayField(TEXT("used"), WriteGear(Gear.Used));
		TArray<TSharedPtr<FJsonValue>> ImplantArr;
		for (const FName Id : Gear.Implants)
		{
			ImplantArr.Add(MakeShared<FJsonValueString>(Id.ToString()));
		}
		GearObj->SetArrayField(TEXT("implants"), ImplantArr);
		GearObj->SetBoolField(TEXT("spare_in_hands"), Gear.bSpareInHands);
		Root->SetObjectField(TEXT("gear"), GearObj);
	}

	// 2. Репутация фракций (25 ступеней)
	if (Factions)
	{
		TArray<TSharedPtr<FJsonValue>> FacArr;
		for (const FFactionRep& Entry : Factions->GetFactionsSnapshot())
		{
			if (!Entry.FactionId.IsNone())
			{
				TSharedRef<FJsonObject> FObj = MakeShared<FJsonObject>();
				FObj->SetStringField(TEXT("faction_id"), Entry.FactionId.ToString());
				FObj->SetNumberField(TEXT("rep"), Entry.Rep);
				FacArr.Add(MakeShared<FJsonValueObject>(FObj));
			}
		}
		Root->SetArrayField(TEXT("factions"), FacArr);
	}

	// 3. Экономика, цех, контракты и почта-телеграф
	if (Econ)
	{
		TSharedRef<FJsonObject> EconObj = MakeShared<FJsonObject>();
		EconObj->SetNumberField(TEXT("wheels"), Econ->GetWheels());
		EconObj->SetNumberField(TEXT("guild_id"), Econ->GetGuildId());
		EconObj->SetStringField(TEXT("guild_name"), Econ->GetGuildName());
		EconObj->SetStringField(TEXT("active_contract_id"), Econ->GetActiveContractId());
		EconObj->SetNumberField(TEXT("active_contract_progress"), Econ->GetActiveContractProgress());
		EconObj->SetNumberField(TEXT("completed_contracts_total"), Econ->GetCompletedContractsTotal());
		EconObj->SetNumberField(TEXT("selected_contract_cursor"), Econ->GetSelectedContractCursor());

		TArray<TSharedPtr<FJsonValue>> MailArr;
		for (const FHoeMailMessage& M : Econ->GetInboxSnapshot())
		{
			TSharedRef<FJsonObject> MObj = MakeShared<FJsonObject>();
			MObj->SetNumberField(TEXT("mail_id"), M.MailId);
			MObj->SetNumberField(TEXT("kind"), static_cast<int32>(M.Kind));
			MObj->SetStringField(TEXT("sender"), M.SenderCallsign);
			MObj->SetStringField(TEXT("subject"), M.Subject);
			MObj->SetNumberField(TEXT("attached_wheels"), M.AttachedWheels);
			MObj->SetStringField(TEXT("attached_item_id"), M.AttachedItemId.IsNone() ? TEXT("") : M.AttachedItemId.ToString());
			MObj->SetStringField(TEXT("attached_item_name"), M.AttachedItemName);
			MObj->SetNumberField(TEXT("attached_item_count"), M.AttachedItemCount);
			MObj->SetNumberField(TEXT("remaining_transit_sec"), M.RemainingTransitSeconds);
			MObj->SetBoolField(TEXT("delivered"), M.bDelivered);
			MailArr.Add(MakeShared<FJsonValueObject>(MObj));
		}
		EconObj->SetArrayField(TEXT("inbox"), MailArr);
		Root->SetObjectField(TEXT("economy"), EconObj);
	}

	// 4. Личное купе «Вечного Состава» (VWS — спринт 24 / F3.6)
	if (const UHoeVwsCompartmentComponent* VwsComp = Character->FindComponentByClass<UHoeVwsCompartmentComponent>())
	{
		TSharedRef<FJsonObject> VwsObj = MakeShared<FJsonObject>();
		VwsObj->SetNumberField(TEXT("style"), static_cast<int32>(VwsComp->GetCompartmentStyle()));
		VwsObj->SetNumberField(TEXT("unlocked_styles_mask"), VwsComp->GetUnlockedStylesMask());
		VwsObj->SetNumberField(TEXT("trophy_mask"), VwsComp->GetTrophyMask());
		VwsObj->SetNumberField(TEXT("stash_brass"), VwsComp->GetStashBrass());
		VwsObj->SetNumberField(TEXT("stash_vein"), VwsComp->GetStashVein());
		Root->SetObjectField(TEXT("vws_compartment"), VwsObj);
	}

	// 5. Арендованный транспорт: срок идёт только в игре.
	if (const AHoeMount* Mount = AHoeMount::FindRented(Character))
	{
		TSharedRef<FJsonObject> MountObj = MakeShared<FJsonObject>();
		MountObj->SetStringField(TEXT("kind"), Mount->GetSpec().Code);
		MountObj->SetNumberField(TEXT("seconds_left"), Mount->GetSecondsLeft());
		MountObj->SetNumberField(TEXT("deposit"), Mount->GetDeposit());
		Root->SetObjectField(TEXT("rented_mount"), MountObj);
	}
	// Жилолёт вне хранения. На хранении его помнит квитанция в сумке.
	if (const AHoeMount* Flyer = AHoeMount::FindFlyer(Character))
	{
		Root->SetNumberField(TEXT("flyer_feed"), Flyer->GetFeed());
	}

	// Шаг стартовой истории. Без этого поля профиль старше неё, обучение ему не нужно.
	Root->SetStringField(TEXT("story_step"), Character->Story->GetStepCode());

	if (OutSlotSlug)
	{
		*OutSlotSlug = SlotSlug;
	}
	return Root;
}

bool UHoePersistenceSubsystem::SaveCharacterSnapshot(const AHoeCharacter* Character, const TCHAR* Reason)
{
	FString SlotSlug;
	const TSharedPtr<FJsonObject> Root = BuildCharacterSnapshotObject(Character, Reason, &SlotSlug);
	if (!Root.IsValid())
	{
		return false;
	}
	const UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	const UHoeInventoryComponent* Inv = Character->FindComponentByClass<UHoeInventoryComponent>();
	const UHoeTaintComponent* Taint = Character->FindComponentByClass<UHoeTaintComponent>();

	FString PrettyJson;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&PrettyJson);
	FJsonSerializer::Serialize(Root.ToSharedRef(), Writer);

	const FString FilePath = GetCharacterFilePath(SlotSlug);
	const bool bSaved = FFileHelper::SaveStringToFile(PrettyJson, *FilePath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	if (bSaved)
	{
		UE_LOG(LogHoePersistence, Log,
			TEXT("[PERSISTENCE] Снапшот %s сохранён (%s): колёсы=%d, импл.=%d, Тлен=%d -> %s"),
			*SlotSlug,
			Reason ? Reason : TEXT("Auto"),
			Econ ? Econ->GetWheels() : 0,
			Inv ? Inv->GetEquippedImplantCount() : 0,
			Taint ? Taint->GetTaint() : 0,
			*FilePath);
		PostSnapshotToBackendAsync(TEXT("/persistence/character"), PrettyJson);
	}
	return bSaved;
}

bool UHoePersistenceSubsystem::LoadCharacterSnapshot(AHoeCharacter* Character)
{
	if (!Character || !Character->HasAuthority())
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (Econ)
	{
		Econ->EnsureWorldCallsignAssigned();
	}

	const FString SlotSlug = Econ ? Econ->GetSlotSlug() : TEXT("Resonator_1");
	const FString FilePath = GetCharacterFilePath(SlotSlug);

	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *FilePath) || JsonText.IsEmpty())
	{
		return false;
	}

	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		UE_LOG(LogHoePersistence, Warning, TEXT("[PERSISTENCE] Повреждён JSON профиля %s"), *FilePath);
		return false;
	}
	return ApplyCharacterSnapshotObject(Character, Root, *FilePath);
}

bool UHoePersistenceSubsystem::ApplyCharacterSnapshotObject(AHoeCharacter* Character, const TSharedPtr<FJsonObject>& Root, const TCHAR* SourceLabel)
{
	if (!Character || !Character->HasAuthority() || !Root.IsValid())
	{
		return false;
	}
	FString Schema;
	if (Root->TryGetStringField(TEXT("schema"), Schema) && Schema != TEXT("hoe_character_v1"))
	{
		UE_LOG(LogHoePersistence, Warning, TEXT("[PERSISTENCE] Неизвестная схема снапшота «%s» (%s) — пропуск"), *Schema, SourceLabel ? SourceLabel : TEXT("?"));
		return false;
	}

	UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (Econ)
	{
		Econ->EnsureWorldCallsignAssigned();
	}
	const FString SlotSlug = Econ ? Econ->GetSlotSlug() : TEXT("Resonator_1");

	// 1. Инвентарь + выбранный чертёж
	UHoeInventoryComponent* Inv = Character->FindComponentByClass<UHoeInventoryComponent>();
	if (Inv)
	{
		FString SavedRecipeStr;
		Root->TryGetStringField(TEXT("selected_recipe_id"), SavedRecipeStr);
		const FName SavedRecipe = SavedRecipeStr.IsEmpty() ? FName(TEXT("BrassRivets")) : FName(*SavedRecipeStr);

		TArray<FHoeItemStack> RestoredItems;
		const TArray<TSharedPtr<FJsonValue>>* ItemsArr = nullptr;
		if (Root->TryGetArrayField(TEXT("items"), ItemsArr) && ItemsArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *ItemsArr)
			{
				const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
				if (Val.IsValid() && Val->TryGetObject(ObjPtr) && ObjPtr && (*ObjPtr).IsValid())
				{
					FString IdStr;
					double CntNum = 0.0;
					(*ObjPtr)->TryGetStringField(TEXT("id"), IdStr);
					(*ObjPtr)->TryGetNumberField(TEXT("count"), CntNum);
					if (!IdStr.IsEmpty() && CntNum > 0.0)
					{
						FHoeItemStack Stack;
						Stack.Id = FName(*IdStr);
						Stack.Count = static_cast<int32>(CntNum);
						RestoredItems.Add(Stack);
					}
				}
			}
		}

		FHoeGearSnapshot Gear;
		const TSharedPtr<FJsonObject>* GearPtr = nullptr;
		const bool bHasGear = Root->TryGetObjectField(TEXT("gear"), GearPtr) && GearPtr && GearPtr->IsValid();
		if (bHasGear)
		{
			const auto ReadGear = [GearPtr](const TCHAR* Field, TArray<FHoeGear>& Out)
			{
				const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
				if (!(*GearPtr)->TryGetArrayField(Field, List))
				{
					return;
				}
				for (const TSharedPtr<FJsonValue>& Val : *List)
				{
					FHoeGear& Item = Out.AddDefaulted_GetRef();
					const TSharedPtr<FJsonObject>* Obj = nullptr;
					FString IdStr;
					if (Val.IsValid() && Val->TryGetObject(Obj) && (*Obj)->TryGetStringField(TEXT("id"), IdStr) && !IdStr.IsEmpty())
					{
						Item.Id = FName(*IdStr);
						(*Obj)->TryGetNumberField(TEXT("wear"), Item.Wear);
					}
				}
			};
			ReadGear(TEXT("worn"), Gear.Worn);
			ReadGear(TEXT("used"), Gear.Used);
			TArray<FString> ImplantIds;
			(*GearPtr)->TryGetStringArrayField(TEXT("implants"), ImplantIds);
			for (const FString& Id : ImplantIds)
			{
				Gear.Implants.Add(FName(*Id));
			}
			(*GearPtr)->TryGetBoolField(TEXT("spare_in_hands"), Gear.bSpareInHands);
		}
		Inv->RestoreSnapshot(RestoredItems, SavedRecipe, bHasGear ? &Gear : nullptr);
	}

	// 2. Тлен + Путь Эхо + выбранный класс оружия / Резонанс-инструмент (спринты 19–21, F3.1–F3.3)
	if (UHoeTaintComponent* Taint = Character->FindComponentByClass<UHoeTaintComponent>())
	{
		double SavedTaint = 0.0;
		if (Root->TryGetNumberField(TEXT("taint"), SavedTaint))
		{
			Taint->SetTaintDirect(static_cast<int32>(SavedTaint));
		}
		bool bSavedEchoPath = false;
		if (Root->TryGetBoolField(TEXT("echo_path_active"), bSavedEchoPath))
		{
			Taint->SetEchoPathDirect(bSavedEchoPath);
		}
	}
	if (UHoeMasteryComponent* Mastery = Character->FindComponentByClass<UHoeMasteryComponent>())
	{
		TArray<int32> RestoredXp;
		const TArray<TSharedPtr<FJsonValue>>* XpArr = nullptr;
		if (Root->TryGetArrayField(TEXT("mastery_xp"), XpArr) && XpArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *XpArr)
			{
				double XpNum = 0.0;
				if (Val.IsValid() && Val->TryGetNumber(XpNum))
				{
					RestoredXp.Add(FMath::Clamp(
						static_cast<int32>(XpNum),
						0,
						UHoeMasteryComponent::MaxTier * UHoeMasteryComponent::XpPerTier));
				}
			}
		}

		TArray<EHoeMasteryTechnique> RestoredTechs;
		const TArray<TSharedPtr<FJsonValue>>* TechArr = nullptr;
		if (Root->TryGetArrayField(TEXT("mastery_techniques"), TechArr) && TechArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *TechArr)
			{
				double TechNum = 0.0;
				if (Val.IsValid() && Val->TryGetNumber(TechNum))
				{
					const int32 ClampedT = FMath::Clamp(static_cast<int32>(TechNum), 0, UHoeMasteryComponent::ProfessionCount);
					RestoredTechs.Add(static_cast<EHoeMasteryTechnique>(ClampedT));
				}
			}
		}

		if (RestoredXp.Num() > 0 || RestoredTechs.Num() > 0)
		{
			Mastery->RestoreSnapshot(RestoredXp, RestoredTechs);
		}
	}
	if (UHoePvpTerritoryComponent* Pvp = Character->FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		bool bFlagged = false;
		bool bInsured = false;
		FString ProtItemStr;
		double BountyVal = 0.0;
		Root->TryGetBoolField(TEXT("pvp_flagged"), bFlagged);
		Root->TryGetBoolField(TEXT("pvp_insured"), bInsured);
		Root->TryGetStringField(TEXT("pvp_protected_item"), ProtItemStr);
		Root->TryGetNumberField(TEXT("pvp_blood_bounty"), BountyVal);
		Pvp->RestoreSnapshot(
			bFlagged,
			bInsured,
			FMath::Max(0, static_cast<int32>(BountyVal)),
			ProtItemStr.IsEmpty() || ProtItemStr.Equals(TEXT("None"), ESearchCase::IgnoreCase) ? NAME_None : FName(*ProtItemStr));
	}
	if (UHoeResonanceToolComponent* ResTools = Character->FindComponentByClass<UHoeResonanceToolComponent>())
	{
		double SavedTool = 0.0;
		if (Root->TryGetNumberField(TEXT("active_tool"), SavedTool))
		{
			const int32 ClampedT = FMath::Clamp(static_cast<int32>(SavedTool), 0, 3);
			ResTools->RestoreSelectedTool(static_cast<EHoeResonanceToolType>(ClampedT));
		}
	}
	if (UHoeVwsCompartmentComponent* VwsComp = Character->FindComponentByClass<UHoeVwsCompartmentComponent>())
	{
		const TSharedPtr<FJsonObject>* VwsPtr = nullptr;
		if (Root->TryGetObjectField(TEXT("vws_compartment"), VwsPtr) && VwsPtr && (*VwsPtr).IsValid())
		{
			const TSharedPtr<FJsonObject>& VObj = *VwsPtr;
			double StyleNum = 0.0, MaskNum = 1.0, TrophyNum = 0.0, SBrass = 0.0, SVein = 0.0;
			VObj->TryGetNumberField(TEXT("style"), StyleNum);
			VObj->TryGetNumberField(TEXT("unlocked_styles_mask"), MaskNum);
			VObj->TryGetNumberField(TEXT("trophy_mask"), TrophyNum);
			VObj->TryGetNumberField(TEXT("stash_brass"), SBrass);
			VObj->TryGetNumberField(TEXT("stash_vein"), SVein);
			const int32 ClampedStyle = FMath::Clamp(static_cast<int32>(StyleNum), 0, 3);
			VwsComp->RestoreSnapshot(
				static_cast<EHoeCompartmentStyle>(ClampedStyle),
				static_cast<int32>(MaskNum),
				static_cast<int32>(TrophyNum),
				static_cast<int32>(SBrass),
				static_cast<int32>(SVein));
		}
	}

	// Арендованный транспорт встаёт рядом с персонажем.
	const TSharedPtr<FJsonObject>* MountPtr = nullptr;
	if (Root->TryGetObjectField(TEXT("rented_mount"), MountPtr) && MountPtr && MountPtr->IsValid() && !AHoeMount::FindRented(Character))
	{
		FString KindCode;
		double SecondsLeft = 0.0, DepositNum = 0.0;
		(*MountPtr)->TryGetStringField(TEXT("kind"), KindCode);
		(*MountPtr)->TryGetNumberField(TEXT("seconds_left"), SecondsLeft);
		(*MountPtr)->TryGetNumberField(TEXT("deposit"), DepositNum);
		const EHoeMountKind MountKind = AHoeMount::FindKind(KindCode);
		if (MountKind != EHoeMountKind::Count && SecondsLeft > 1.0)
		{
			AHoeMount::SpawnRented(*Character, MountKind, FMath::Min(static_cast<float>(SecondsLeft), AHoeMount::MaxRentSeconds), FMath::Max(0, static_cast<int32>(DepositNum)), nullptr);
		}
	}

	FString StoryStep;
	Root->TryGetStringField(TEXT("story_step"), StoryStep);
	Character->Story->RestoreCode(StoryStep);

	double FlyerFeed = 0.0;
	if (Root->TryGetNumberField(TEXT("flyer_feed"), FlyerFeed) && !AHoeMount::FindFlyer(Character))
	{
		AHoeMount::SpawnFlyer(*Character, static_cast<float>(FlyerFeed), nullptr);
	}

	// 3. Репутация фракций
	if (UHoeFactionComponent* Factions = Character->FindComponentByClass<UHoeFactionComponent>())
	{
		TArray<FFactionRep> RestoredFacs;
		const TArray<TSharedPtr<FJsonValue>>* FacArr = nullptr;
		if (Root->TryGetArrayField(TEXT("factions"), FacArr) && FacArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *FacArr)
			{
				const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
				if (Val.IsValid() && Val->TryGetObject(ObjPtr) && ObjPtr && (*ObjPtr).IsValid())
				{
					FString FacIdStr;
					double RepVal = 0.0;
					(*ObjPtr)->TryGetStringField(TEXT("faction_id"), FacIdStr);
					(*ObjPtr)->TryGetNumberField(TEXT("rep"), RepVal);
					if (!FacIdStr.IsEmpty())
					{
						FFactionRep Entry;
						Entry.FactionId = FName(*FacIdStr);
						Entry.Rep = FMath::Clamp(static_cast<int32>(RepVal), -100, 100);
						RestoredFacs.Add(Entry);
					}
				}
			}
		}
		Factions->RestoreSnapshot(RestoredFacs);
	}

	// 4. Экономика, цех, контракты и почта
	if (Econ)
	{
		const TSharedPtr<FJsonObject>* EconObjPtr = nullptr;
		if (Root->TryGetObjectField(TEXT("economy"), EconObjPtr) && EconObjPtr && (*EconObjPtr).IsValid())
		{
			const TSharedPtr<FJsonObject>& EObj = *EconObjPtr;
			double WheelsNum = UHoeCombatSettings::Get().StartingWheels;
			double GuildIdNum = 0.0;
			FString GuildNameStr;
			FString ActiveContractStr;
			double ContractProgNum = 0.0;
			double CompletedTotalNum = 0.0;
			double CursorNum = 0.0;

			EObj->TryGetNumberField(TEXT("wheels"), WheelsNum);
			EObj->TryGetNumberField(TEXT("guild_id"), GuildIdNum);
			EObj->TryGetStringField(TEXT("guild_name"), GuildNameStr);
			EObj->TryGetStringField(TEXT("active_contract_id"), ActiveContractStr);
			EObj->TryGetNumberField(TEXT("active_contract_progress"), ContractProgNum);
			EObj->TryGetNumberField(TEXT("completed_contracts_total"), CompletedTotalNum);
			EObj->TryGetNumberField(TEXT("selected_contract_cursor"), CursorNum);

			TArray<FHoeMailMessage> RestoredInbox;
			const TArray<TSharedPtr<FJsonValue>>* MailArr = nullptr;
			if (EObj->TryGetArrayField(TEXT("inbox"), MailArr) && MailArr)
			{
				for (const TSharedPtr<FJsonValue>& Val : *MailArr)
				{
					const TSharedPtr<FJsonObject>* MPtr = nullptr;
					if (Val.IsValid() && Val->TryGetObject(MPtr) && MPtr && (*MPtr).IsValid())
					{
						const TSharedPtr<FJsonObject>& MObj = *MPtr;
						FHoeMailMessage Msg;
						double MailIdNum = 0.0;
						double KindNum = 0.0;
						double AttWheels = 0.0;
						double AttCount = 0.0;
						double RemSec = 0.0;
						FString ItemIdStr;
						MObj->TryGetNumberField(TEXT("mail_id"), MailIdNum);
						MObj->TryGetNumberField(TEXT("kind"), KindNum);
						MObj->TryGetStringField(TEXT("sender"), Msg.SenderCallsign);
						MObj->TryGetStringField(TEXT("subject"), Msg.Subject);
						MObj->TryGetNumberField(TEXT("attached_wheels"), AttWheels);
						MObj->TryGetStringField(TEXT("attached_item_id"), ItemIdStr);
						MObj->TryGetStringField(TEXT("attached_item_name"), Msg.AttachedItemName);
						MObj->TryGetNumberField(TEXT("attached_item_count"), AttCount);
						MObj->TryGetNumberField(TEXT("remaining_transit_sec"), RemSec);
						MObj->TryGetBoolField(TEXT("delivered"), Msg.bDelivered);

						Msg.MailId = static_cast<int32>(MailIdNum);
						Msg.Kind = (static_cast<int32>(KindNum) == static_cast<int32>(EHoeMailKind::RailParcel))
							? EHoeMailKind::RailParcel
							: EHoeMailKind::TelegraphWire;
						Msg.AttachedWheels = static_cast<int32>(AttWheels);
						Msg.AttachedItemId = ItemIdStr.IsEmpty() ? NAME_None : FName(*ItemIdStr);
						Msg.AttachedItemCount = static_cast<int32>(AttCount);
						Msg.RemainingTransitSeconds = static_cast<float>(FMath::Max(0.0, RemSec));
						RestoredInbox.Add(Msg);
					}
				}
			}

			Econ->RestoreSnapshot(
				static_cast<int32>(WheelsNum),
				static_cast<int32>(GuildIdNum),
				GuildNameStr,
				ActiveContractStr,
				static_cast<int32>(ContractProgNum),
				static_cast<int32>(CompletedTotalNum),
				static_cast<int32>(CursorNum),
				RestoredInbox);
		}
	}

	// Синхронизировать KPI имплантов и визуал персонажа
	if (UHoeMetricsLogger* Metrics = Character->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->SyncRestoredProgression(Inv ? Inv->GetEquippedImplantCount() : 0);
	}
	Character->RefreshBodyVisuals();

	UE_LOG(LogHoePersistence, Log,
		TEXT("[PERSISTENCE] Восстановлен профиль %s (%s): колёсы=%d, импл.=%d/8, Тлен=%d"),
		*SlotSlug,
		SourceLabel ? SourceLabel : TEXT("?"),
		Econ ? Econ->GetWheels() : 0,
		Inv ? Inv->GetEquippedImplantCount() : 0,
		Character->Taint ? Character->Taint->GetTaint() : 0);

	return true;
}

bool UHoePersistenceSubsystem::WipeCharacterSnapshot(AHoeCharacter* Character)
{
	if (!Character || !Character->HasAuthority())
	{
		return false;
	}

	UHoeSocialEconomyComponent* Econ = Character->FindComponentByClass<UHoeSocialEconomyComponent>();
	if (Econ)
	{
		Econ->EnsureWorldCallsignAssigned();
	}
	const FString SlotSlug = Econ ? Econ->GetSlotSlug() : TEXT("Resonator_1");
	const FString FilePath = GetCharacterFilePath(SlotSlug);
	IFileManager::Get().Delete(*FilePath, false, true, true);

	if (UHoeInventoryComponent* Inv = Character->FindComponentByClass<UHoeInventoryComponent>())
	{
		Inv->RestoreSnapshot(TArray<FHoeItemStack>(), TEXT("BrassRivets"));
	}
	if (UHoeTaintComponent* Taint = Character->FindComponentByClass<UHoeTaintComponent>())
	{
		Taint->SetTaintDirect(0);
		Taint->SetEchoPathDirect(false);
	}
	if (UHoeResonanceToolComponent* ResTools = Character->FindComponentByClass<UHoeResonanceToolComponent>())
	{
		ResTools->RestoreSelectedTool(EHoeResonanceToolType::PullHook);
		ResTools->VentHeat(100.0f);
	}
	if (UHoeMasteryComponent* Mastery = Character->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->RestoreSnapshot(TArray<int32>(), TArray<EHoeMasteryTechnique>());
	}
	if (UHoePvpTerritoryComponent* Pvp = Character->FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		Pvp->RestoreSnapshot(false, false, 0, NAME_None);
	}
	if (UHoeVwsCompartmentComponent* VwsComp = Character->FindComponentByClass<UHoeVwsCompartmentComponent>())
	{
		VwsComp->RestoreSnapshot(EHoeCompartmentStyle::AshwoodTimber, 1, 0, 0, 0);
	}
	if (UHoeFactionComponent* Factions = Character->FindComponentByClass<UHoeFactionComponent>())
	{
		const FName CanonicalIds[] = {
			UHoeFactionComponent::TinkersFactionId,
			UHoeFactionComponent::SynodFactionId,
			UHoeFactionComponent::EternalTrainFactionId,
			UHoeFactionComponent::WheelEmpireFactionId,
			UHoeFactionComponent::CarversFactionId,
			UHoeFactionComponent::FreeBaroniesFactionId,
			UHoeFactionComponent::EchoBrethrenFactionId
		};
		TArray<FFactionRep> FreshFacs;
		for (const FName& FacId : CanonicalIds)
		{
			FFactionRep Entry;
			Entry.FactionId = FacId;
			Entry.Rep = 0;
			FreshFacs.Add(Entry);
		}
		Factions->RestoreSnapshot(FreshFacs);
	}
	if (Econ)
	{
		Econ->RestoreSnapshot(
			FMath::Max(0, UHoeCombatSettings::Get().StartingWheels),
			0,
			FString(),
			FString(),
			0,
			0,
			0,
			TArray<FHoeMailMessage>());
	}
	if (UHoeMetricsLogger* Metrics = Character->FindComponentByClass<UHoeMetricsLogger>())
	{
		Metrics->SyncRestoredProgression(0);
	}
	Character->RefreshBodyVisuals();

	UE_LOG(LogHoePersistence, Log, TEXT("[PERSISTENCE] Профиль %s сброшен до стартового состояния"), *SlotSlug);
	return true;
}

bool UHoePersistenceSubsystem::SaveRegionSnapshot(const AHoeRegionEconomyManager* Manager, const TCHAR* Reason)
{
	if (!Manager || !Manager->HasAuthority())
	{
		return false;
	}
	// Спринт 30 / F4.5: при статическом зонировании регион пишет только зона-владелец (UHoeShardSettings::RegionOwnerZone),
	// иначе два процесса затирали бы общий region_ashwood.json друг друга (lost update).
	if (!UHoeShardSubsystem::IsRegionAuthority(Manager->GetWorld()))
	{
		UE_LOG(LogHoePersistence, Log, TEXT("[PERSISTENCE] Регион не сохранён (%s): эта зона шарда не владелец региона"), Reason ? Reason : TEXT("Auto"));
		return false;
	}

	int32 NextLotId = 1, NextGuildId = 1, NextMailId = 1, NextTxId = 1000;
	Manager->GetCountersSnapshot(NextLotId, NextGuildId, NextMailId, NextTxId);

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schema"), TEXT("hoe_region_v1"));
	Root->SetStringField(TEXT("region_id"), TEXT("Ashwood"));
	Root->SetNumberField(TEXT("active_biome"), static_cast<int32>(AHoeBiomeManager::FindActiveBiome(Manager->GetWorld())));
	Root->SetStringField(TEXT("saved_utc"), FDateTime::UtcNow().ToIso8601());
	Root->SetStringField(TEXT("reason"), Reason ? Reason : TEXT("Auto"));
	Root->SetNumberField(TEXT("next_lot_id"), NextLotId);
	Root->SetNumberField(TEXT("next_guild_id"), NextGuildId);
	Root->SetNumberField(TEXT("next_mail_id"), NextMailId);
	Root->SetNumberField(TEXT("next_tx_id"), NextTxId);

	TArray<TSharedPtr<FJsonValue>> LotsArr;
	for (const FHoeAuctionLot& Lot : Manager->GetAuctionLots())
	{
		TSharedRef<FJsonObject> LObj = MakeShared<FJsonObject>();
		LObj->SetNumberField(TEXT("lot_id"), Lot.LotId);
		LObj->SetStringField(TEXT("region_id"), Lot.RegionId.ToString());
		LObj->SetStringField(TEXT("seller"), Lot.SellerCallsign);
		LObj->SetStringField(TEXT("item_id"), Lot.ItemId.ToString());
		LObj->SetStringField(TEXT("item_display_name"), Lot.ItemDisplayName);
		LObj->SetNumberField(TEXT("count"), Lot.Count);
		LObj->SetNumberField(TEXT("price_wheels"), Lot.PriceWheels);
		LObj->SetBoolField(TEXT("station_supply"), Lot.bStationSupply);
		LotsArr.Add(MakeShared<FJsonValueObject>(LObj));
	}
	Root->SetArrayField(TEXT("auction_lots"), LotsArr);

	TArray<TSharedPtr<FJsonValue>> GuildsArr;
	for (const FHoeGuildRecord& G : Manager->GetGuilds())
	{
		TSharedRef<FJsonObject> GObj = MakeShared<FJsonObject>();
		GObj->SetNumberField(TEXT("guild_id"), G.GuildId);
		GObj->SetStringField(TEXT("guild_name"), G.GuildName);
		GObj->SetStringField(TEXT("founder"), G.FounderCallsign);
		GObj->SetStringField(TEXT("founder_slot"), G.FounderSlot);
		GObj->SetNumberField(TEXT("member_count"), G.MemberCount);
		GObj->SetNumberField(TEXT("treasury_wheels"), G.TreasuryWheels);
		GObj->SetNumberField(TEXT("platform_tier"), G.PlatformTier);

		TArray<TSharedPtr<FJsonValue>> StorageArr;
		for (const FHoeItemStack& S : G.Storage)
		{
			if (!S.Id.IsNone() && S.Count > 0)
			{
				TSharedRef<FJsonObject> SObj = MakeShared<FJsonObject>();
				SObj->SetStringField(TEXT("item_id"), S.Id.ToString());
				SObj->SetNumberField(TEXT("count"), S.Count);
				StorageArr.Add(MakeShared<FJsonValueObject>(SObj));
			}
		}
		GObj->SetArrayField(TEXT("storage"), StorageArr);
		GuildsArr.Add(MakeShared<FJsonValueObject>(GObj));
	}
	Root->SetArrayField(TEXT("guilds"), GuildsArr);

	// Спринт 28 / F4.3: блоки season_* пишет фасад — свежий снимок активного сезона + сохранённый прогресс
	// выключенных сезонов (деактивация Game Feature не стирает season_s1_campaign из файла).
	UHoeSeasonSubsystem::WriteRegionSnapshot(Manager->GetWorld(), *Root);

	FString PrettyJson;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&PrettyJson);
	FJsonSerializer::Serialize(Root, Writer);

	const FString FilePath = GetRegionFilePath();
	const bool bSaved = FFileHelper::SaveStringToFile(PrettyJson, *FilePath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	if (bSaved)
	{
		PostSnapshotToBackendAsync(TEXT("/persistence/region"), PrettyJson);
	}
	return bSaved;
}

bool UHoePersistenceSubsystem::LoadRegionSnapshot(AHoeRegionEconomyManager* Manager)
{
	if (!Manager || !Manager->HasAuthority())
	{
		return false;
	}

	const FString FilePath = GetRegionFilePath();
	FString JsonText;
	if (!FFileHelper::LoadFileToString(JsonText, *FilePath) || JsonText.IsEmpty())
	{
		return false;
	}

	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		return false;
	}

	double NextLotNum = 1.0, NextGuildNum = 1.0, NextMailNum = 1.0, NextTxNum = 1000.0;
	Root->TryGetNumberField(TEXT("next_lot_id"), NextLotNum);
	Root->TryGetNumberField(TEXT("next_guild_id"), NextGuildNum);
	Root->TryGetNumberField(TEXT("next_mail_id"), NextMailNum);
	Root->TryGetNumberField(TEXT("next_tx_id"), NextTxNum);

	TArray<FHoeAuctionLot> RestoredLots;
	const TArray<TSharedPtr<FJsonValue>>* LotsArr = nullptr;
	if (Root->TryGetArrayField(TEXT("auction_lots"), LotsArr) && LotsArr)
	{
		for (const TSharedPtr<FJsonValue>& Val : *LotsArr)
		{
			const TSharedPtr<FJsonObject>* LPtr = nullptr;
			if (Val.IsValid() && Val->TryGetObject(LPtr) && LPtr && (*LPtr).IsValid())
			{
				const TSharedPtr<FJsonObject>& LObj = *LPtr;
				FHoeAuctionLot Lot;
				double LotIdNum = 0.0, CntNum = 0.0, PriceNum = 0.0;
				FString RegStr, ItemStr;
				LObj->TryGetNumberField(TEXT("lot_id"), LotIdNum);
				LObj->TryGetStringField(TEXT("region_id"), RegStr);
				LObj->TryGetStringField(TEXT("seller"), Lot.SellerCallsign);
				LObj->TryGetStringField(TEXT("item_id"), ItemStr);
				LObj->TryGetStringField(TEXT("item_display_name"), Lot.ItemDisplayName);
				LObj->TryGetNumberField(TEXT("count"), CntNum);
				LObj->TryGetNumberField(TEXT("price_wheels"), PriceNum);
				LObj->TryGetBoolField(TEXT("station_supply"), Lot.bStationSupply);

				if (!ItemStr.IsEmpty() && CntNum > 0.0)
				{
					Lot.LotId = static_cast<int32>(LotIdNum);
					Lot.RegionId = RegStr.IsEmpty() ? FName(TEXT("AshPine")) : FName(*RegStr);
					Lot.ItemId = FName(*ItemStr);
					Lot.Count = static_cast<int32>(CntNum);
					Lot.PriceWheels = static_cast<int32>(PriceNum);
					RestoredLots.Add(Lot);
				}
			}
		}
	}

	TArray<FHoeGuildRecord> RestoredGuilds;
	const TArray<TSharedPtr<FJsonValue>>* GuildsArr = nullptr;
	if (Root->TryGetArrayField(TEXT("guilds"), GuildsArr) && GuildsArr)
	{
		for (const TSharedPtr<FJsonValue>& Val : *GuildsArr)
		{
			const TSharedPtr<FJsonObject>* GPtr = nullptr;
			if (Val.IsValid() && Val->TryGetObject(GPtr) && GPtr && (*GPtr).IsValid())
			{
				const TSharedPtr<FJsonObject>& GObj = *GPtr;
				FHoeGuildRecord G;
				double GIdNum = 0.0, MemberCntNum = 1.0, TreasNum = 0.0, PlatTierNum = 1.0;
				GObj->TryGetNumberField(TEXT("guild_id"), GIdNum);
				GObj->TryGetStringField(TEXT("guild_name"), G.GuildName);
				GObj->TryGetStringField(TEXT("founder"), G.FounderCallsign);
				GObj->TryGetStringField(TEXT("founder_slot"), G.FounderSlot);
				GObj->TryGetNumberField(TEXT("member_count"), MemberCntNum);
				GObj->TryGetNumberField(TEXT("treasury_wheels"), TreasNum);
				GObj->TryGetNumberField(TEXT("platform_tier"), PlatTierNum);
				G.GuildId = static_cast<int32>(GIdNum);
				G.MemberCount = FMath::Max(1, static_cast<int32>(MemberCntNum));
				G.TreasuryWheels = static_cast<int32>(TreasNum);
				G.PlatformTier = FMath::Clamp(static_cast<int32>(PlatTierNum), 1, 3);

				const TArray<TSharedPtr<FJsonValue>>* SArr = nullptr;
				if (GObj->TryGetArrayField(TEXT("storage"), SArr) && SArr)
				{
					for (const TSharedPtr<FJsonValue>& SVal : *SArr)
					{
						const TSharedPtr<FJsonObject>* SPtr = nullptr;
						if (SVal.IsValid() && SVal->TryGetObject(SPtr) && SPtr && (*SPtr).IsValid())
						{
							FHoeItemStack Stack;
							FString SIdStr;
							double SCnt = 0.0;
							(*SPtr)->TryGetStringField(TEXT("item_id"), SIdStr);
							(*SPtr)->TryGetNumberField(TEXT("count"), SCnt);
							if (!SIdStr.IsEmpty() && SCnt > 0.0)
							{
								Stack.Id = FName(*SIdStr);
								Stack.Count = static_cast<int32>(SCnt);
								G.Storage.Add(Stack);
							}
						}
					}
				}

				if (G.GuildId > 0 && !G.GuildName.IsEmpty())
				{
					RestoredGuilds.Add(G);
				}
			}
		}
	}

	double SavedBiomeNum = 0.0;
	if (Root->TryGetNumberField(TEXT("active_biome"), SavedBiomeNum))
	{
		if (UWorld* RegWorld = Manager->GetWorld())
		{
			if (AHoeBiomeManager* BiomeMgr = AHoeBiomeManager::GetOrSpawn(RegWorld))
			{
				const int32 ClampedB = FMath::Clamp(static_cast<int32>(SavedBiomeNum), 0, FHoeBiomeLibrary::BiomeCount - 1);
				BiomeMgr->SetActiveBiome(static_cast<EHoeBiomeId>(ClampedB), false);
			}
		}
	}

	// Спринт 28 / F4.3: блоки season_* кэшируются фасадом; активный сезон восстанавливается сразу,
	// выключенный — при следующей активации его Game Feature-плагина.
	UHoeSeasonSubsystem::ReadRegionSnapshot(Manager->GetWorld(), *Root);

	if (RestoredLots.Num() == 0 && RestoredGuilds.Num() == 0)
	{
		return false;
	}

	Manager->RestoreRegionSnapshot(
		RestoredLots,
		RestoredGuilds,
		static_cast<int32>(NextLotNum),
		static_cast<int32>(NextGuildNum),
		static_cast<int32>(NextMailNum),
		static_cast<int32>(NextTxNum));

	UE_LOG(LogHoePersistence, Log,
		TEXT("[PERSISTENCE] Экономика «Пепельного бора» восстановлена: лотов=%d, цехов=%d (TX #%d)"),
		RestoredLots.Num(),
		RestoredGuilds.Num(),
		static_cast<int32>(NextTxNum));
	return true;
}

void UHoePersistenceSubsystem::SaveAllActiveSnapshots(const TCHAR* Reason)
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client)
	{
		return;
	}

	for (TActorIterator<AHoeCharacter> It(World); It; ++It)
	{
		if (const AHoeCharacter* Char = *It)
		{
			if (Char->HasAuthority() && !UHoeShardSubsystem::ShouldSuppressEndPlaySave(Char))
			{
				SaveCharacterSnapshot(Char, Reason);
			}
		}
	}

	for (TActorIterator<AHoeRegionEconomyManager> It(World); It; ++It)
	{
		if (const AHoeRegionEconomyManager* Mgr = *It)
		{
			if (Mgr->HasAuthority())
			{
				SaveRegionSnapshot(Mgr, Reason);
			}
		}
	}
}
