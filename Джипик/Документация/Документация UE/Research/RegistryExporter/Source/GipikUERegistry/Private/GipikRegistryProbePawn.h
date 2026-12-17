#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "GipikRegistryProbePawn.generated.h"

UCLASS(Blueprintable)
class AGipikRegistryProbePawn : public APawn
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Registry Probe", meta=(ExposeOnSpawn="true"))
    int32 RegistryProbeValue = 73;
};
