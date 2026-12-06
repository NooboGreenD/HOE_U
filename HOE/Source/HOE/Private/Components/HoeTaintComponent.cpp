#include "Components/HoeTaintComponent.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"
#include "Components/HoeFactionComponent.h"
#include "Components/HoeMasteryComponent.h"
#include "PvP/HoePvpTerritoryComponent.h"
#include "Settings/HoeCombatSettings.h"
#include "World/HoeBiomeManager.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeTaint, Log, All);

UHoeTaintComponent::UHoeTaintComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UHoeTaintComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(UHoeTaintComponent, Taint);
	DOREPLIFETIME(UHoeTaintComponent, bEchoPathActive);
}

int32 UHoeTaintComponent::GetMaxTaint() const
{
	const UHoeCombatSettings& S = UHoeCombatSettings::Get();
	return S.bEnforceSliceTaintCap ? FMath::Clamp(S.SliceTaintCap, 25, 100) : 100;
}

void UHoeTaintComponent::AddTaint(int32 Amount)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	int32 ScaledAmount = Amount;
	if (const UWorld* World = GetWorld())
	{
		const float BiomeTaintMult = AHoeBiomeManager::FindActiveProfile(World).TaintGainMult;
		if (BiomeTaintMult > 1.01f)
		{
			const UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>();
			if (!Mastery || !Mastery->HasActiveTechnique(EHoeMasteryTechnique::SporeFilter))
			{
				ScaledAmount = FMath::Max(1, FMath::RoundToInt(static_cast<float>(Amount) * BiomeTaintMult));
			}
		}
	}

	const int32 OldTaint = Taint;
	const int32 MaxVal = GetMaxTaint();
	Taint = FMath::Clamp(Taint + ScaledAmount, 0, MaxVal);

	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
	{
		OwnerChar->RefreshBodyVisuals();
	}

	if (OldTaint < 75 && Taint >= 75)
	{
		UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::FogChimeManifest, EHoeTactileImpulse::ResonanceTremor, 0.8f);
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			210,
			5.0f,
			FColor::Purple,
			TEXT("[Шёпот жил ≥75!] Голос Ковчега проступает сквозь швы (урон ×1.28, реген ×0.65)"));
	}
	if (OldTaint < 100 && Taint >= 100)
	{
		UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::EchoMercyChime, EHoeTactileImpulse::ResonanceTremor, 1.0f);
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			210,
			6.0f,
			FColor::Cyan,
			TEXT("[ЭХО-ПОРОГ 100!] Выбор: [↓] принять Путь Эхо (×1.38 урон, анафема Синода) или [Home -> E] Обряд Синода"));
	}

	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен: %d/%d"), Taint, MaxVal);
}

void UHoeTaintComponent::ReduceTaint(int32 Amount)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || Amount <= 0)
	{
		return;
	}

	const int32 MaxVal = GetMaxTaint();
	Taint = FMath::Clamp(Taint - Amount, 0, MaxVal);
	if (Taint < 50 && bEchoPathActive)
	{
		bEchoPathActive = false;
	}
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
	{
		OwnerChar->RefreshBodyVisuals();
	}
	UE_LOG(LogHoeTaint, Log, TEXT("[HOE] Тлен очищен (-%d): %d/%d"), Amount, Taint, MaxVal);
}

void UHoeTaintComponent::SetTaintDirect(int32 NewTaint)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}

	Taint = FMath::Clamp(NewTaint, 0, GetMaxTaint());
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
	{
		OwnerChar->RefreshBodyVisuals();
	}
}

void UHoeTaintComponent::SetEchoPathDirect(bool bInEcho)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority())
	{
		return;
	}
	bEchoPathActive = bInEcho;
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
	{
		OwnerChar->RefreshBodyVisuals();
	}
}

void UHoeTaintComponent::RequestToggleEchoPath()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerToggleEchoPath_Implementation();
	}
	else
	{
		ServerToggleEchoPath();
	}
}

void UHoeTaintComponent::ServerToggleEchoPath_Implementation()
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor)
	{
		return;
	}

	if (bEchoPathActive)
	{
		bEchoPathActive = false;
		if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
		{
			OwnerChar->RefreshBodyVisuals();
		}
		UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::EchoMercyChime, EHoeTactileImpulse::ParrySpark, 0.7f);
		AHoeCharacter::NotifyActorToast(OwnerActor, 210, 4.5f, FColor::Cyan, TEXT("[Путь Эхо свёрнут] Трансформация приглушена (Тлен остаётся — очисти у Синода [Home])"));
		return;
	}

	if (Taint < 100)
	{
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			210,
			3.8f,
			FColor::Silver,
			FString::Printf(TEXT("[Путь Эхо ↓] Требуется Эхо-порог Тлена 100/100 (сейчас %d/%d; тест: [X])"), Taint, GetMaxTaint()));
		return;
	}

	bEchoPathActive = true;
	if (UHoeFactionComponent* Factions = OwnerActor->FindComponentByClass<UHoeFactionComponent>())
	{
		Factions->AddRep(UHoeFactionComponent::EchoBrethrenFactionId, 8);
		Factions->AddRep(UHoeFactionComponent::CarversFactionId, 6);
		Factions->AddRep(UHoeFactionComponent::SynodFactionId, -35);
		Factions->AddRep(UHoeFactionComponent::WheelEmpireFactionId, -20);
	}
	if (UHoePvpTerritoryComponent* Pvp = OwnerActor->FindComponentByClass<UHoePvpTerritoryComponent>())
	{
		Pvp->AddBloodBounty(25, TEXT("Анафема Латунного Синода (Путь Эхо)"));
	}
	if (UHoeMasteryComponent* Mastery = OwnerActor->FindComponentByClass<UHoeMasteryComponent>())
	{
		Mastery->GrantProfessionXp(EHoeProfessionId::VeinCarver, 30);
	}
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(OwnerActor))
	{
		OwnerChar->RefreshBodyVisuals();
	}

	UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::FogChimeManifest, EHoeTactileImpulse::ResonanceTremor, 1.1f);
	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		210,
		5.5f,
		FColor::Turquoise,
		TEXT("[ПУТЬ ЭХО ПРИНЯТ!] Урон ×1.38, иммунитет срыва клапана, Эхо-братства +8 / Резчики +6 | Анафема Синода -35!"));
}

void UHoeTaintComponent::CleanseEchoPath()
{
	if (bEchoPathActive)
	{
		bEchoPathActive = false;
		if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
		{
			OwnerChar->RefreshBodyVisuals();
		}
	}
}

float UHoeTaintComponent::GetDamageMultiplier() const
{
	if (bEchoPathActive)
	{
		return 1.38f;
	}
	if (Taint >= 100)
	{
		return 1.30f;
	}
	if (Taint >= 75)
	{
		return 1.28f;
	}
	if (Taint >= 50)
	{
		return 1.18f;
	}
	if (Taint >= 25)
	{
		return 1.10f;
	}
	return 1.0f;
}

float UHoeTaintComponent::GetRegenMultiplier() const
{
	if (bEchoPathActive)
	{
		return 0.90f;
	}
	if (Taint >= 100)
	{
		return 0.55f;
	}
	if (Taint >= 75)
	{
		return 0.65f;
	}
	return 1.0f;
}

const TCHAR* UHoeTaintComponent::GetThresholdLabel() const
{
	if (bEchoPathActive)
	{
		return TEXT("ПУТЬ ЭХО ×1.38 · анафема Синода");
	}
	if (Taint >= 100)
	{
		return TEXT("Эхо-порог 100! [↓] Путь Эхо / [Home] Синод");
	}
	if (Taint >= 75)
	{
		return TEXT("Шёпот жил ×1.28 · реген ×0.65");
	}
	if (Taint >= 50)
	{
		return TEXT("Тлен ×1.18");
	}
	if (Taint >= 25)
	{
		return TEXT("Знак Эхо ×1.10");
	}
	return TEXT("Чист");
}

void UHoeTaintComponent::OnRep_TaintState()
{
	if (AHoeCharacter* OwnerChar = Cast<AHoeCharacter>(GetOwner()))
	{
		OwnerChar->RefreshBodyVisuals();
	}
}
