#include "Components/HoeMasteryComponent.h"
#include "Audio/HoeAudioTactileSubsystem.h"
#include "Character/HoeCharacter.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Net/UnrealNetwork.h"

DEFINE_LOG_CATEGORY_STATIC(LogHoeMastery, Log, All);

UHoeMasteryComponent::UHoeMasteryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
	EnsureArraysSized();
}

void UHoeMasteryComponent::BeginPlay()
{
	Super::BeginPlay();
	EnsureArraysSized();
}

void UHoeMasteryComponent::EnsureArraysSized()
{
	if (ProfessionXp.Num() != ProfessionCount)
	{
		ProfessionXp.SetNumZeroed(ProfessionCount);
	}
	if (EquippedTechniques.Num() != ActiveSlotCount)
	{
		EquippedTechniques.Init(EHoeMasteryTechnique::None, ActiveSlotCount);
	}
}

void UHoeMasteryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UHoeMasteryComponent, ProfessionXp);
	DOREPLIFETIME(UHoeMasteryComponent, EquippedTechniques);
	DOREPLIFETIME(UHoeMasteryComponent, SelectedCursor);
}

const TCHAR* UHoeMasteryComponent::GetBranchName(EHoeProfessionId Profession)
{
	const uint8 Idx = static_cast<uint8>(Profession);
	if (Idx < 3) return TEXT("Клинок");
	if (Idx < 6) return TEXT("Пар");
	if (Idx < 9) return TEXT("Жила");
	return TEXT("Слово");
}

const TCHAR* UHoeMasteryComponent::GetProfessionDisplayName(EHoeProfessionId Profession)
{
	switch (Profession)
	{
		case EHoeProfessionId::Duelist:        return TEXT("Фехтовальщик");
		case EHoeProfessionId::Shieldbreaker:  return TEXT("Щитолом");
		case EHoeProfessionId::BeastHunter:    return TEXT("Зверобой");
		case EHoeProfessionId::Blacksmith:     return TEXT("Кузнец");
		case EHoeProfessionId::Gunsmith:       return TEXT("Стрелок-механик");
		case EHoeProfessionId::RailEngineer:   return TEXT("Машинист");
		case EHoeProfessionId::TinkerSurgeon:  return TEXT("Жестянщик");
		case EHoeProfessionId::VeinCarver:     return TEXT("Проводник-резчик");
		case EHoeProfessionId::Apothecary:     return TEXT("Аптекарь-травник");
		case EHoeProfessionId::Pathfinder:     return TEXT("Следопыт");
		case EHoeProfessionId::CaravanCourier: return TEXT("Курьер-караванщик");
		case EHoeProfessionId::GuildSteward:
		default:                               return TEXT("Цеховой старшина");
	}
}

EHoeMasteryTechnique UHoeMasteryComponent::GetTechniqueForProfession(EHoeProfessionId Profession)
{
	const uint8 Idx = static_cast<uint8>(Profession);
	return static_cast<EHoeMasteryTechnique>(FMath::Clamp<int32>(static_cast<int32>(Idx) + 1, 1, 12));
}

const TCHAR* UHoeMasteryComponent::GetTechniqueDisplayName(EHoeMasteryTechnique Technique)
{
	switch (Technique)
	{
		case EHoeMasteryTechnique::ExecutionerEdge: return TEXT("Доводка лезвия");
		case EHoeMasteryTechnique::IronShoulder:    return TEXT("Железное плечо");
		case EHoeMasteryTechnique::MercyTracker:    return TEXT("Тропа Зверобоя");
		case EHoeMasteryTechnique::TemperedSpring:  return TEXT("Калёная рессора");
		case EHoeMasteryTechnique::QuickBreech:     return TEXT("Скорый затвор");
		case EHoeMasteryTechnique::CoolManifold:    return TEXT("Холодный коллектор");
		case EHoeMasteryTechnique::SurgicalSeam:    return TEXT("Чистый шов");
		case EHoeMasteryTechnique::CarverPact:      return TEXT("Клеймо Резчика");
		case EHoeMasteryTechnique::SporeFilter:     return TEXT("Угольный фильтр");
		case EHoeMasteryTechnique::DeepEchoSense:   return TEXT("Дальний звон");
		case EHoeMasteryTechnique::RoadCharter:     return TEXT("Подорожная грамота");
		case EHoeMasteryTechnique::FreeMarketSeal:  return TEXT("Печать старшины");
		case EHoeMasteryTechnique::None:
		default:                                    return TEXT("—");
	}
}

const TCHAR* UHoeMasteryComponent::GetTechniqueEffectDesc(EHoeMasteryTechnique Technique)
{
	switch (Technique)
	{
		case EHoeMasteryTechnique::ExecutionerEdge: return TEXT("слабая точка головы ×1.8 вместо ×1.5");
		case EHoeMasteryTechnique::IronShoulder:    return TEXT("-25% стамины на блок и рывок");
		case EHoeMasteryTechnique::MercyTracker:    return TEXT("+15% урона по зверям и +1 жила за пощаду");
		case EHoeMasteryTechnique::TemperedSpring:  return TEXT("+12% базового урона холодного оружия");
		case EHoeMasteryTechnique::QuickBreech:     return TEXT("перезарядка пар-винтовки 3.0 с вместо 4.5 с");
		case EHoeMasteryTechnique::CoolManifold:    return TEXT("-25% нагрева всех Резонанс-инструментов");
		case EHoeMasteryTechnique::SurgicalSeam:    return TEXT("-1 к приросту Тлена при прошивке имплантов");
		case EHoeMasteryTechnique::CarverPact:      return TEXT("потолок веса жилы расширен с 20 до 28");
		case EHoeMasteryTechnique::SporeFilter:     return TEXT("+20% регена стамины и иммунитет к дрожи гибели");
		case EHoeMasteryTechnique::DeepEchoSense:   return TEXT("радиус «Чутья» 85 м (до 5 целей)");
		case EHoeMasteryTechnique::RoadCharter:     return TEXT("+25% колёс за контракты и караваны");
		case EHoeMasteryTechnique::FreeMarketSeal:  return TEXT("+1 сырьё при полном истощении ноды");
		case EHoeMasteryTechnique::None:
		default:                                    return TEXT("пустой слот");
	}
}

int32 UHoeMasteryComponent::GetProfessionTier(EHoeProfessionId Profession) const
{
	const int32 Idx = static_cast<int32>(Profession);
	if (!ProfessionXp.IsValidIndex(Idx))
	{
		return 0;
	}
	return FMath::Clamp(ProfessionXp[Idx] / XpPerTier, 0, MaxTier);
}

int32 UHoeMasteryComponent::GetTotalTiersSum() const
{
	int32 Sum = 0;
	for (int32 i = 0; i < ProfessionCount && i < ProfessionXp.Num(); ++i)
	{
		Sum += FMath::Clamp(ProfessionXp[i] / XpPerTier, 0, MaxTier);
	}
	return Sum;
}

bool UHoeMasteryComponent::HasActiveTechnique(EHoeMasteryTechnique Technique) const
{
	if (Technique == EHoeMasteryTechnique::None)
	{
		return false;
	}
	return EquippedTechniques.Contains(Technique);
}

void UHoeMasteryComponent::GrantProfessionXp(EHoeProfessionId Profession, int32 XpAmount)
{
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor || !OwnerActor->HasAuthority() || XpAmount <= 0)
	{
		return;
	}

	EnsureArraysSized();
	const int32 Idx = static_cast<int32>(Profession);
	if (!ProfessionXp.IsValidIndex(Idx))
	{
		return;
	}

	const int32 OldTier = GetProfessionTier(Profession);
	ProfessionXp[Idx] = FMath::Clamp(ProfessionXp[Idx] + XpAmount, 0, MaxTier * XpPerTier);
	const int32 NewTier = GetProfessionTier(Profession);

	if (NewTier > OldTier)
	{
		const EHoeMasteryTechnique Tech = GetTechniqueForProfession(Profession);
		if (OldTier < UnlockTechniqueTier && NewTier >= UnlockTechniqueTier)
		{
			// Автоэкипировка в свободный слот связки, если есть пустое место!
			bool bAutoEquipped = false;
			if (!EquippedTechniques.Contains(Tech))
			{
				for (int32 Slot = 0; Slot < EquippedTechniques.Num(); ++Slot)
				{
					if (EquippedTechniques[Slot] == EHoeMasteryTechnique::None)
					{
						EquippedTechniques[Slot] = Tech;
						bAutoEquipped = true;
						break;
					}
				}
			}

			UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::BrassAntlerRing, EHoeTactileImpulse::ParrySpark, 0.7f);
			AHoeCharacter::NotifyActorToast(
				OwnerActor,
				215,
				5.0f,
				FColor::Yellow,
				FString::Printf(
					TEXT("[Мастерство: %s тир %d/100!] Открыта техника «%s» (%s)%s"),
					GetProfessionDisplayName(Profession),
					NewTier,
					GetTechniqueDisplayName(Tech),
					GetTechniqueEffectDesc(Tech),
					bAutoEquipped ? TEXT(" — вписана в слот!") : TEXT(" — [→ / ↑] для связки")));
		}
		else if ((NewTier % 5) == 0)
		{
			AHoeCharacter::NotifyActorToast(
				OwnerActor,
				215,
				3.2f,
				FColor::Cyan,
				FString::Printf(TEXT("[Промысел · %s] %s: тир %d/%d"),
					GetBranchName(Profession), GetProfessionDisplayName(Profession), NewTier, MaxTier));
		}
	}
}

void UHoeMasteryComponent::CycleMasteryCursor()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerCycleMasteryCursor_Implementation();
	}
	else
	{
		ServerCycleMasteryCursor();
	}
}

void UHoeMasteryComponent::ServerCycleMasteryCursor_Implementation()
{
	EnsureArraysSized();
	SelectedCursor = (SelectedCursor + 1) % ProfessionCount;
	const EHoeProfessionId Prof = static_cast<EHoeProfessionId>(SelectedCursor);
	const int32 Tier = GetProfessionTier(Prof);
	const EHoeMasteryTechnique Tech = GetTechniqueForProfession(Prof);
	const bool bUnlocked = Tier >= UnlockTechniqueTier;
	const bool bEquipped = HasActiveTechnique(Tech);

	AHoeCharacter::NotifyActorToast(
		GetOwner(),
		216,
		4.8f,
		bEquipped ? FColor::Green : (bUnlocked ? FColor::Yellow : FColor::Cyan),
		FString::Printf(
			TEXT("[Мастерство «→» %d/12 · %s] %s (тир %d/100) -> «%s»: %s [%s | ↑ %s]"),
			SelectedCursor + 1,
			GetBranchName(Prof),
			GetProfessionDisplayName(Prof),
			Tier,
			GetTechniqueDisplayName(Tech),
			GetTechniqueEffectDesc(Tech),
			bEquipped ? TEXT("АКТИВНА") : (bUnlocked ? TEXT("открыта") : TEXT("нужен тир 10")),
			bUnlocked ? TEXT("вписать/снять") : TEXT("практикум +10 тиров")));
}

void UHoeMasteryComponent::ActivateOrTrainSelected()
{
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		ServerActivateOrTrainSelected_Implementation();
	}
	else
	{
		ServerActivateOrTrainSelected();
	}
}

void UHoeMasteryComponent::UseProfession_Implementation(EHoeProfessionId Profession)
{
	SelectedCursor = FMath::Clamp(static_cast<int32>(Profession), 0, ProfessionCount - 1);
	ServerActivateOrTrainSelected_Implementation();
}

void UHoeMasteryComponent::ServerActivateOrTrainSelected_Implementation()
{
	EnsureArraysSized();
	AActor* OwnerActor = GetOwner();
	if (!OwnerActor)
	{
		return;
	}

	const EHoeProfessionId Prof = static_cast<EHoeProfessionId>(FMath::Clamp(SelectedCursor, 0, ProfessionCount - 1));
	const int32 Tier = GetProfessionTier(Prof);
	const EHoeMasteryTechnique Tech = GetTechniqueForProfession(Prof);

	if (Tier < UnlockTechniqueTier)
	{
		GrantProfessionXp(Prof, UnlockTechniqueTier * XpPerTier);
		return;
	}

	// Если уже в связке — снимаем; иначе ставим в свободный или циклический слот 1..3.
	const int32 ExistingIdx = EquippedTechniques.IndexOfByKey(Tech);
	if (ExistingIdx != INDEX_NONE)
	{
		EquippedTechniques[ExistingIdx] = EHoeMasteryTechnique::None;
		AHoeCharacter::NotifyActorToast(
			OwnerActor,
			216,
			3.5f,
			FColor::Silver,
			FString::Printf(TEXT("[Связка техник] Снята «%s» из слота %d/3"), GetTechniqueDisplayName(Tech), ExistingIdx + 1));
		return;
	}

	int32 TargetSlot = EquippedTechniques.IndexOfByKey(EHoeMasteryTechnique::None);
	if (TargetSlot == INDEX_NONE)
	{
		TargetSlot = NextEquipSlotIdx % ActiveSlotCount;
		NextEquipSlotIdx = (NextEquipSlotIdx + 1) % ActiveSlotCount;
	}
	EquippedTechniques[TargetSlot] = Tech;

	UHoeAudioTactileSubsystem::NotifyActorFeedback(OwnerActor, EHoeSoundCue::ParryClang, EHoeTactileImpulse::None, 0.5f);
	AHoeCharacter::NotifyActorToast(
		OwnerActor,
		216,
		4.2f,
		FColor::Green,
		FString::Printf(TEXT("[Связка техник · слот %d/3] Вписана «%s» (%s)"),
			TargetSlot + 1, GetTechniqueDisplayName(Tech), GetTechniqueEffectDesc(Tech)));
}

FString UHoeMasteryComponent::BuildHudSummaryLine() const
{
	const EHoeProfessionId CurProf = static_cast<EHoeProfessionId>(FMath::Clamp(SelectedCursor, 0, ProfessionCount - 1));
	FString SlotsText;
	for (int32 i = 0; i < ActiveSlotCount; ++i)
	{
		if (i > 0) SlotsText += TEXT(" · ");
		const EHoeMasteryTechnique T = EquippedTechniques.IsValidIndex(i) ? EquippedTechniques[i] : EHoeMasteryTechnique::None;
		SlotsText += GetTechniqueDisplayName(T);
	}

	return FString::Printf(
		TEXT("Промыслы Σ%d тир. | Связка [→/↑]: %s | Курсор: %s (%d/100)"),
		GetTotalTiersSum(),
		*SlotsText,
		GetProfessionDisplayName(CurProf),
		GetProfessionTier(CurProf));
}

void UHoeMasteryComponent::RestoreSnapshot(const TArray<int32>& InXp, const TArray<EHoeMasteryTechnique>& InEquipped)
{
	EnsureArraysSized();
	for (int32 i = 0; i < ProfessionCount && i < InXp.Num(); ++i)
	{
		ProfessionXp[i] = FMath::Clamp(InXp[i], 0, MaxTier * XpPerTier);
	}
	for (int32 s = 0; s < ActiveSlotCount && s < InEquipped.Num(); ++s)
	{
		EquippedTechniques[s] = InEquipped[s];
	}
}
