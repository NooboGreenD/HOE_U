#include "Persistence/HoePersistenceSubsystem.h"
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

bool UHoePersistenceSubsystem::SaveCharacterSnapshot(const AHoeCharacter* Character, const TCHAR* Reason)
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
	const UHoeInventoryComponent* Inv = Character->FindComponentByClass<UHoeInventoryComponent>();
	const UHoeTaintComponent* Taint = Character->FindComponentByClass<UHoeTaintComponent>();
	const UHoeFactionComponent* Factions = Character->FindComponentByClass<UHoeFactionComponent>();
	const UHoeCombatComponent* Combat = Character->FindComponentByClass<UHoeCombatComponent>();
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
	Root->SetNumberField(TEXT("equipped_weapon"), Combat ? static_cast<int32>(Combat->GetWeaponClass()) : 0);
	Root->SetNumberField(TEXT("active_tool"), ResTools ? static_cast<int32>(ResTools->GetActiveTool()) : 0);

	// Мастерство (спринт 20, F3.2): 12 профессий × 100 тиров и 3 слота техник
	if (Mastery)
	{
		TArray<TSharedPtr<FJsonValue>> ProfArr;
		for (const FHoeProfessionEntry& Entry : Mastery->GetProfessionsSnapshot())
		{
			TSharedRef<FJsonObject> PObj = MakeShared<FJsonObject>();
			PObj->SetNumberField(TEXT("id"), static_cast<int32>(Entry.Profession));
			PObj->SetNumberField(TEXT("tier"), Entry.Tier);
			PObj->SetNumberField(TEXT("xp"), Entry.Xp);
			ProfArr.Add(MakeShared<FJsonValueObject>(PObj));
		}
		Root->SetArrayField(TEXT("mastery_professions"), ProfArr);

		TArray<TSharedPtr<FJsonValue>> TechArr;
		for (EHoeMasteryTechnique Tech : Mastery->GetEquippedTechniquesSnapshot())
		{
			TechArr.Add(MakeShared<FJsonValueNumber>(static_cast<int32>(Tech)));
		}
		Root->SetArrayField(TEXT("mastery_techniques"), TechArr);
	}

	// Территориальный статус PvP и страховка экспедиции (спринт 21, F3.3)
	if (Pvp)
	{
		Root->SetBoolField(TEXT("pvp_flagged"), Pvp->IsPvpFlagged());
		Root->SetBoolField(TEXT("pvp_insured"), Pvp->HasExpeditionInsurance());
		Root->SetStringField(TEXT("pvp_protected_item"), Pvp->GetProtectedItemId().ToString());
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

	FString PrettyJson;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&PrettyJson);
	FJsonSerializer::Serialize(Root, Writer);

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
		Inv->RestoreSnapshot(RestoredItems, SavedRecipe);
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
		TArray<FHoeProfessionEntry> RestoredProfs;
		const TArray<TSharedPtr<FJsonValue>>* ProfArr = nullptr;
		if (Root->TryGetArrayField(TEXT("mastery_professions"), ProfArr) && ProfArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *ProfArr)
			{
				const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
				if (Val.IsValid() && Val->TryGetObject(ObjPtr) && ObjPtr && (*ObjPtr).IsValid())
				{
					double IdNum = 0.0;
					double TierNum = 0.0;
					double XpNum = 0.0;
					(*ObjPtr)->TryGetNumberField(TEXT("id"), IdNum);
					(*ObjPtr)->TryGetNumberField(TEXT("tier"), TierNum);
					(*ObjPtr)->TryGetNumberField(TEXT("xp"), XpNum);
					const int32 ClampedId = FMath::Clamp(static_cast<int32>(IdNum), 0, UHoeMasteryComponent::ProfessionCount - 1);
					FHoeProfessionEntry Entry;
					Entry.Profession = static_cast<EHoeProfessionId>(ClampedId);
					Entry.Tier = FMath::Clamp(static_cast<int32>(TierNum), 0, UHoeMasteryComponent::MaxProfessionTier);
					Entry.Xp = FMath::Max(0, static_cast<int32>(XpNum));
					RestoredProfs.Add(Entry);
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

		if (RestoredProfs.Num() > 0 || RestoredTechs.Num() > 0)
		{
			Mastery->RestoreSnapshot(RestoredProfs, RestoredTechs);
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
			ProtItemStr.IsEmpty() || ProtItemStr.Equals(TEXT("None"), ESearchCase::IgnoreCase) ? NAME_None : FName(*ProtItemStr),
			FMath::Max(0, static_cast<int32>(BountyVal)));
	}
	if (UHoeCombatComponent* Combat = Character->FindComponentByClass<UHoeCombatComponent>())
	{
		double SavedWeapon = 0.0;
		if (Root->TryGetNumberField(TEXT("equipped_weapon"), SavedWeapon))
		{
			const int32 ClampedW = FMath::Clamp(static_cast<int32>(SavedWeapon), 0, 4);
			Combat->RestoreEquippedWeapon(static_cast<EHoeWeaponClass>(ClampedW));
		}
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
		TEXT("[PERSISTENCE] Восстановлен профиль %s: колёсы=%d, импл.=%d/8, Тлен=%d"),
		*SlotSlug,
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
	if (UHoeCombatComponent* Combat = Character->FindComponentByClass<UHoeCombatComponent>())
	{
		Combat->RestoreEquippedWeapon(EHoeWeaponClass::SwordAndShield);
	}
	if (UHoeResonanceToolComponent* ResTools = Character->FindComponentByClass<UHoeResonanceToolComponent>())
	{
		ResTools->RestoreSelectedTool(EHoeResonanceToolType::PullHook);
		ResTools->VentHeat(100.0f);
	}
	if (UHoeMasteryComponent* Mastery = Character->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->RestoreSnapshot(TArray<FHoeProfessionEntry>(), TArray<EHoeMasteryTechnique>());
	}
	if (UHoePvpTerritoryComponent* Pvp = Character->FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		Pvp->RestoreSnapshot(false, false, NAME_None, 0);
	}
	if (UHoeFactionComponent* Factions = Character->FindComponentByClass<UHoeFactionComponent>())
	{
		TArray<FName> CanonicalIds;
		UHoeFactionComponent::GetAllCanonicalFactionIds(CanonicalIds);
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

	int32 NextLotId = 1, NextGuildId = 1, NextMailId = 1, NextTxId = 1000;
	Manager->GetCountersSnapshot(NextLotId, NextGuildId, NextMailId, NextTxId);

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schema"), TEXT("hoe_region_v1"));
	Root->SetStringField(TEXT("region_id"), TEXT("Ashwood"));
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
		GObj->SetNumberField(TEXT("member_count"), G.MemberCount);
		GObj->SetNumberField(TEXT("treasury_wheels"), G.TreasuryWheels);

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
				double GIdNum = 0.0, MemberCntNum = 1.0, TreasNum = 0.0;
				GObj->TryGetNumberField(TEXT("guild_id"), GIdNum);
				GObj->TryGetStringField(TEXT("guild_name"), G.GuildName);
				GObj->TryGetStringField(TEXT("founder"), G.FounderCallsign);
				GObj->TryGetNumberField(TEXT("member_count"), MemberCntNum);
				GObj->TryGetNumberField(TEXT("treasury_wheels"), TreasNum);
				G.GuildId = static_cast<int32>(GIdNum);
				G.MemberCount = FMath::Max(1, static_cast<int32>(MemberCntNum));
				G.TreasuryWheels = static_cast<int32>(TreasNum);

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
			if (Char->HasAuthority())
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
