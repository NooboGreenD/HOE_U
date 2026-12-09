#include "Transport/HoeRentYard.h"
#include "Character/HoeCharacter.h"
#include "Economy/HoeSocialEconomyComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

const FName AHoeRentYard::ReturnId = TEXT("Return");
const FName AHoeRentYard::ExtendId = TEXT("Extend");
const FName AHoeRentYard::AbandonId = TEXT("Abandon");

namespace
{
	/** Из tools/ue-editor/transport_meshes.py: стойка смотрителя и середины стойл в осях модели двора. */
	const FVector YardCounter(250.0, 470.0, 0.0);
	const double YardStalls[] = { -470.0, -130.0, 210.0 };
	constexpr int32 YardToast = 432;

	/** Двор держит коллизию, поэтому модель нужна и выделенному серверу: не через FHoeArtKit. */
	UStaticMesh* LoadYardMesh(const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/HOE/Art/Kit/Meshes/SM_Kit_%s.SM_Kit_%s"), *Name, *Name);
		return LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

AHoeRentYard::AHoeRentYard()
{
	InteractableTag = TEXT("RentYard");
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Static);
	Yard = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Yard"));
	Yard->SetupAttachment(RootComponent);
	Yard->SetMobility(EComponentMobility::Static);
	Yard->SetRelativeLocation(-YardCounter);
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(YardStalls); ++Index)
	{
		UStaticMeshComponent* Stall = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Stall%d"), Index));
		Stall->SetupAttachment(RootComponent);
		Stall->SetMobility(EComponentMobility::Static);
		Stall->SetRelativeLocation(FVector(-60.0, YardStalls[Index], 4.0) - YardCounter);
		Stalls.Add(Stall);
	}
}

void AHoeRentYard::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// Модели сохраняются в карте вместе с актором.
	Yard->SetStaticMesh(LoadYardMesh(TEXT("RentYard")));
	for (int32 Index = 0; Index < Stalls.Num(); ++Index)
	{
		Stalls[Index]->SetStaticMesh(Offers.IsValidIndex(Index) ? LoadYardMesh(FString(AHoeMount::GetSpec(Offers[Index]).Code) + TEXT("Show")) : nullptr);
	}
}

FString AHoeRentYard::GetBlocked(const AHoeCharacter& Client, FName Id) const
{
	const AHoeMount* Mount = AHoeMount::FindRented(&Client);
	const int32 Wheels = Client.Economy->GetWheels();
	if (!Mount && (Id == AbandonId || Id == ReturnId || Id == ExtendId))
	{
		return TEXT("Сейчас вы ничего не арендуете");
	}
	if (Id == AbandonId)
	{
		return FString();
	}
	if (Id == ReturnId)
	{
		return Mount->GetRider() ? TEXT("Сначала сойдите на землю")
			: FVector::Dist(Mount->GetActorLocation(), GetActorLocation()) > ReturnReachCm ? TEXT("Подведите транспорт к двору") : TEXT("");
	}
	if (Id == ExtendId)
	{
		return Mount->GetSecondsLeft() + AHoeMount::RentSeconds > AHoeMount::MaxRentSeconds ? TEXT("Больше двух часов вперёд не берут")
			: Wheels < Mount->GetSpec().RentWheels ? TEXT("Не хватает колёс") : TEXT("");
	}
	const EHoeMountKind Kind = AHoeMount::FindKind(Id.ToString());
	if (Kind == EHoeMountKind::Count || !Offers.Contains(Kind))
	{
		return TEXT("На этой станции не держат");
	}
	const FHoeMountSpec& Spec = AHoeMount::GetSpec(Kind);
	return Mount ? TEXT("Сначала верните прежний") : Wheels < Spec.RentWheels + Spec.DepositWheels ? TEXT("Не хватает колёс") : TEXT("");
}

bool AHoeRentYard::FindExit(FTransform& Out) const
{
	// Перед навесом, мордой от двора; занятое место пропускается.
	const FCollisionQueryParams Query(TEXT("HoeRentExit"), false);
	const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(GetActorRotation().Yaw));
	for (const double X : { 640.0, 900.0 })
	{
		for (const double Y : { 60.0, 270.0, -150.0, -360.0, 480.0, -570.0 })
		{
			const FVector Place = GetActorTransform().TransformPosition(FVector(X, Y, 0.0) - YardCounter);
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, Place + FVector(0.0, 0.0, 250.0), Place - FVector(0.0, 0.0, 400.0), ECC_Pawn, Query)
				|| Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.85 || FMath::Abs(Hit.ImpactPoint.Z - GetActorLocation().Z) > 150.0)
			{
				continue;
			}
			if (!GetWorld()->OverlapBlockingTestByChannel(Hit.ImpactPoint + FVector(0.0, 0.0, 125.0), Turn, ECC_Pawn, FCollisionShape::MakeBox(FVector(115.0, 70.0, 80.0)), Query))
			{
				Out = FTransform(Turn, Hit.ImpactPoint);
				return true;
			}
		}
	}
	return false;
}

void AHoeRentYard::Serve(AHoeCharacter& Client, FName Id)
{
	const auto Say = [&Client](const FColor& Color, const FString& Text) { AHoeCharacter::NotifyActorToast(&Client, YardToast, 6.0f, Color, Text); };
	const FString Blocked = GetBlocked(Client, Id);
	if (!Blocked.IsEmpty())
	{
		Say(FColor::Orange, Blocked);
		return;
	}
	AHoeMount* Mount = AHoeMount::FindRented(&Client);
	if (Id == ReturnId)
	{
		Client.Economy->AddWheels(Mount->GetDeposit(), TEXT("Прокат: возврат залога"));
		Say(FColor::Green, FString::Printf(TEXT("%s: принято. Залог вернули, %d колёс."), Mount->GetSpec().Title, Mount->GetDeposit()));
		Mount->Destroy();
		return;
	}
	if (Id == AbandonId)
	{
		Say(FColor::Orange, FString::Printf(TEXT("%s: двор заберёт сам. Залог остался двору."), Mount->GetSpec().Title));
		Mount->Destroy();
		return;
	}
	if (Id == ExtendId)
	{
		if (Client.Economy->TrySpendWheels(Mount->GetSpec().RentWheels, TEXT("Прокат: продление")))
		{
			Mount->AddRentSeconds(AHoeMount::RentSeconds);
			Say(FColor::Green, TEXT("Прокат продлён на полчаса"));
		}
		return;
	}

	const EHoeMountKind Kind = AHoeMount::FindKind(Id.ToString());
	const FHoeMountSpec& Spec = AHoeMount::GetSpec(Kind);
	FTransform Place;
	if (!FindExit(Place))
	{
		Say(FColor::Orange, TEXT("Перед двором нет свободного места"));
		return;
	}
	if (!Client.Economy->TrySpendWheels(Spec.RentWheels + Spec.DepositWheels, TEXT("Прокат: плата и залог")))
	{
		return;
	}
	if (AHoeMount::SpawnRented(Client, Kind, AHoeMount::RentSeconds, Spec.DepositWheels, &Place))
	{
		Say(FColor::Green, FString::Printf(TEXT("%s ждёт перед двором. Прокат на полчаса."), Spec.Title));
	}
	else
	{
		Client.Economy->AddWheels(Spec.RentWheels + Spec.DepositWheels, TEXT("Прокат: отмена"));
	}
}
