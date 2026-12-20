#pragma once

#include "GameFramework/Actor.h"
#include "HoeRailPathController.generated.h"

class AHoeRailNetwork;
class UInstancedStaticMeshComponent;
class USceneComponent;
class USplineComponent;

/** Редактируемый сплайн одного направленного перегона. Применение меняет только связанную запись сети. */
UCLASS(Blueprintable, BlueprintType)
class HOEWORLDBUILDER_API AHoeRailPathController : public AActor
{
	GENERATED_BODY()

public:
	AHoeRailPathController();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Path")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Path")
	TObjectPtr<USplineComponent> RailSpline;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Network")
	TObjectPtr<AHoeRailNetwork> TargetNetwork;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Network")
	FString LineTitle = TEXT("Новый перегон");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Network", meta = (ClampMin = "0"))
	int32 Section = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Network", meta = (ClampMin = "-1"))
	int32 NextSection = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Validation", meta = (ClampMin = "200.0", Units = "cm"))
	double SampleSpacingCm = 2000.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Validation", meta = (ClampMin = "100.0", Units = "cm"))
	double MinimumRadiusCm = 14000.0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Validation", meta = (ClampMin = "0.001", ClampMax = "0.25"))
	double MaximumGrade = 0.012;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	FString LastReport;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	double PreviewLengthCm = 0.0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	double PreviewMinimumRadiusCm = 0.0;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Result")
	double PreviewMaximumGrade = 0.0;

	/** Семплирует сплайн и обновляет только редакторское отображение пути. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void BuildPreview();

	/** Добавляет перегон или заменяет ранее связанный. Не сохраняет карту автоматически. */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "HOE")
	void ApplyToNetwork();

	UFUNCTION(BlueprintPure, Category = "HOE")
	bool IsPreviewValid() const { return bPreviewValid; }

protected:
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	bool BuildSample(TArray<FVector>& WorldPoints);

	UPROPERTY(VisibleAnywhere, Category = "Path")
	TObjectPtr<UInstancedStaticMeshComponent> PreviewTrack;

	UPROPERTY()
	bool bPreviewValid = false;

	UPROPERTY()
	int32 BoundLineIndex = INDEX_NONE;

	UPROPERTY()
	TObjectPtr<AHoeRailNetwork> BoundNetwork;
};
