#pragma once

#include "Interaction/HoeInteractable.h"
#include "HoeAirMast.generated.h"

class AHoeAirLift;
class AHoeCharacter;
class AHoeMount;
class UStaticMeshComponent;

/** Вид мачты по биому (docs/23 §1). */
UENUM(BlueprintType)
enum class EHoeMastLook : uint8
{
	Larch,
	Granite,
	White,
	Light,
	Iron
};

/**
 * Причальная мачта Воздушного бюро (docs/23 §1, docs/44): касса у подножия, ярус жилолётов, галерея лайнера.
 * Начало на полу цоколя, лайнер встаёт со стороны +X. Подъёмник, кассу и стойку смотрителя ставит сервер.
 */
UCLASS()
class HOE_API AHoeAirMast : public AActor
{
	GENERATED_BODY()

public:
	AHoeAirMast();

	static constexpr int32 LevelCount = 3;
	static const double Levels[LevelCount];
	/** Взлётная площадка яруса. */
	static const FVector Pad;

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

	static AHoeAirMast* FindByCode(const UWorld* World, FName InCode);
	static FString GetTitleOf(const UWorld* World, FName InCode);
	/** Ближайшая мачта в этом радиусе. */
	static AHoeAirMast* FindNear(const UWorld* World, const FVector& Place, double ReachCm);

	/** Почему сейчас не летают; пусто, если погода лётная. Явь и одиннадцатый день Мельницы. */
	static FString GetClosedText(const UWorld* World, const FVector& Place);

	/** Куда на галерее ставят пассажира. */
	FVector GetGalleryPlace() const;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	FName Code;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	FString Title;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "HOE|Air")
	EHoeMastLook Look = EHoeMastLook::Larch;

protected:
	virtual void BeginPlay() override;

private:
	void Dress();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Body;

	/** Решётки шахты на трёх уровнях. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TArray<TObjectPtr<UStaticMeshComponent>> Doors;

	/** Калитка галереи: открыта, пока у мачты лайнер. */
	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Gate;

	TWeakObjectPtr<AHoeAirLift> Lift;
};

/** Паровой подъёмник мачты. Место кабины считается от времени сервера. К ждущему у решётки приходит сам. */
UCLASS()
class HOE_API AHoeAirLift : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeAirLift();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract(const APawn* Interactor) const override;
	virtual void Interact(APawn* Interactor) override;

	FString GetPromptText() const;

	UFUNCTION(BlueprintPure, Category = "HOE|Air")
	bool IsMoving() const;

	/** Уровень, где кабина стоит; на ходу INDEX_NONE. */
	UFUNCTION(BlueprintPure, Category = "HOE|Air")
	int32 GetStopLevel() const { return IsMoving() ? INDEX_NONE : To; }

	UPROPERTY(Replicated)
	TObjectPtr<AHoeAirMast> Mast;

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override {}

private:
	bool Contains(const FVector& Place) const;
	/** Куда повезёт E этого пассажира. */
	int32 ChooseLevel(const APawn& Passenger) const;
	void Go(int32 Level, int32 InGoal);
	double GetTravelSeconds() const;
	void TickServer();

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Cabin;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Door;

	UPROPERTY(Replicated)
	int8 From = 0;

	UPROPERTY(Replicated)
	int8 To = 0;

	UPROPERTY(Replicated)
	double StartAt = -1000.0;

	/** Сервер: куда едем в итоге; по пути кабина стоит на ярусе. */
	int32 Goal = 0;
	float WatchIn = 0.0f;
};

/** Касса Воздушного бюро у подножия мачты: билет и ближайшие рейсы в обе стороны. */
UCLASS()
class HOE_API AHoeAirStop : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeAirStop();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Interact(APawn* Interactor) override;

	FString GetPromptText() const;

	UPROPERTY(Replicated)
	TObjectPtr<AHoeAirMast> Mast;

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override {}

private:
	FString GetTimes() const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Booth;
};

/** Стойка смотрителя яруса: лицензия Синода, сборка, хранение и корм жилолёта (docs/44 §4). */
UCLASS()
class HOE_API AHoeFlyerDesk : public AHoeInteractable
{
	GENERATED_BODY()

public:
	AHoeFlyerDesk();

	static const FName LicenceOp;
	static const FName BuildOp;
	static const FName TakeOp;
	static const FName StoreOp;
	static const FName FeedOp;
	static const FName HaulOp;

	static constexpr int32 LicenceWheels = 400;
	static constexpr int32 MinSynodRep = 0;
	static constexpr int32 TakeWheels = 10;
	static constexpr int32 HaulWheels = 80;
	static constexpr double ReachCm = 2600.0;

	/** Чертёжный набор, из которого жилолёт собирают. */
	static FName KitId() { return TEXT("FlyerKit"); }
	static FName LicenceId() { return TEXT("CellLicence"); }
	static FName FeedId() { return TEXT("LiveOre"); }
	/** Квитанция: жилолёт стоит у мачты с этим кодом. */
	static FName GetStubId(FName MastCode) { return FName(*(TEXT("FlyerStub-") + MastCode.ToString())); }
	/** Код мачты, где хранится жилолёт игрока; None, если он не на хранении. */
	static FName FindStored(const AHoeCharacter& Client);
	/** Код мачты из квитанции; None, если это не квитанция. */
	static FName GetStubMast(FName ItemId);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Чего не хватает для услуги; пусто, если можно. */
	FString GetBlocked(const AHoeCharacter& Client, FName Op) const;
	/** Сервер. */
	void Serve(AHoeCharacter& Client, FName Op);

	bool IsNear(const AHoeMount& Flyer) const;

	UPROPERTY(Replicated)
	TObjectPtr<AHoeAirMast> Mast;

protected:
	virtual void BeginPlay() override;
	virtual void ApplyGreyboxPalette() override {}

private:
	/** Свободно ли место на площадке. */
	bool FindPad(FTransform& Out) const;

	UPROPERTY(VisibleAnywhere, Category = "HOE|Air")
	TObjectPtr<UStaticMeshComponent> Desk;
};
