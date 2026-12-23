#pragma once
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "World/HoeBiomeMap.h"

// Read-only mesh bins for PCG workers. Identical offline and on a headless server.
// Ridges overlap one another and the landscape. Always plant on the upper envelope.
namespace HoeWestPlant
{
    struct FBin
    {
        TArray<int32> Faces;
        TArray<int32> Rails;
    };

    class FSurface
    {
        static FIntPoint Cell(double X,double Y)
        {
            return FIntPoint(FMath::FloorToInt32(X/4800.),FMath::FloorToInt32(Y/4800.));
        }
        TMap<FIntPoint,FBin> Bins;
        struct FFace { FVector A, U, V; double Inv; };
        struct FSegment { FVector2D A, U; double Inv; };
        TArray<FFace> Faces;
        TArray<FSegment> Rails;
        void Bin(double X0,double Y0,double X1,double Y1,int32 Index,bool bRail)
        {
            const FIntPoint Lo=Cell(X0,Y0), Hi=Cell(X1,Y1);
            for (int32 X=Lo.X; X<=Hi.X; ++X)
            for (int32 Y=Lo.Y; Y<=Hi.Y; ++Y)
            {
                FBin& B=Bins.FindOrAdd(FIntPoint(X,Y));
                (bRail ? B.Rails : B.Faces).Add(Index);
            }
        }
    public:
        explicit FSurface(const TCHAR* Filename)
        {
            TArray<uint8> Bytes;
            const FString Path=FPaths::ProjectContentDir()/TEXT("HOE/World/West/PlantData")/Filename;
            if (!FFileHelper::LoadFileToArray(Bytes,*Path) || Bytes.Num()<16) return;
            int32 Size[4];
            FMemory::Memcpy(Size,Bytes.GetData(),16);
            const int32 V=Size[1], T=Size[2], S=Size[3];
            if (Size[0]!=50502 || V<=0 || T<=0 || S<=0 || 16+12LL*(int64(V)+T)+16LL*S!=Bytes.Num()) return;
            int32 Offset=16;
            auto Float=[&]() {float F; FMemory::Memcpy(&F,Bytes.GetData()+Offset,4); Offset+=4; return double(F);};
            TArray<FVector> P;
            P.Reserve(V);
            for (int32 I=0;I<V;++I)
            {
                const double X=Float(), Y=Float(), Z=Float();
                P.Emplace(X,Y,Z);
            }
            Faces.Reserve(T);
            for (int32 I=0;I<T;++I)
            {
                int32 Id[3];
                FMemory::Memcpy(Id,Bytes.GetData()+Offset,12);
                Offset+=12;
                if (!P.IsValidIndex(Id[0]) || !P.IsValidIndex(Id[1]) || !P.IsValidIndex(Id[2])) continue;
                const FVector A=P[Id[0]], B=P[Id[1]], C=P[Id[2]], U=B-A, W=C-A;
                const double Det=U.X*W.Y-U.Y*W.X;
                if (FMath::Abs(Det)<1.e-6) continue;
                const int32 J=Faces.Add(FFace{A,U,W,1./Det});
                Bin(FMath::Min3(A.X,B.X,C.X),FMath::Min3(A.Y,B.Y,C.Y),FMath::Max3(A.X,B.X,C.X),FMath::Max3(A.Y,B.Y,C.Y),J,false);
            }
            Rails.Reserve(S);
            for (int32 I=0;I<S;++I)
            {
                const double X=Float(),Y=Float(),X1=Float(),Y1=Float();
                const FVector2D U(X1-X,Y1-Y);
                const int32 J=Rails.Add(FSegment{FVector2D(X,Y),U,1./FMath::Max(1.,U.SizeSquared())});
                Bin(FMath::Min(X,X1)-8450.,FMath::Min(Y,Y1)-8450.,FMath::Max(X,X1)+8450.,FMath::Max(Y,Y1)+8450.,J,true);
            }
            UE_LOG(LogTemp,Display,TEXT("Western PCG %s: %d triangles, %d rail spans"),Filename,Faces.Num(),Rails.Num());
        }
        void Apply(double X,double Y,UHoeBiomeMap::FSample& Out) const
        {
            const FBin* B=Bins.Find(Cell(X,Y));
            if (!B) return;
            for (int32 J:B->Faces)
            {
                const FFace& F=Faces[J];
                const double Dx=X-F.A.X,Dy=Y-F.A.Y;
                const double U=(Dx*F.V.Y-Dy*F.V.X)*F.Inv;
                const double V=(Dy*F.U.X-Dx*F.U.Y)*F.Inv;
                if (U>=-1.e-8 && V>=-1.e-8 && U+V<=1.00000001)
                    Out.Z=FMath::Max(Out.Z,F.A.Z+U*F.U.Z+V*F.V.Z);
            }
            if (B->Rails.IsEmpty()) return;
            double Best=FMath::Square(8450.);
            for (int32 J:B->Rails)
            {
                const FSegment& L=Rails[J];
                const FVector2D D=FVector2D(X,Y)-L.A;
                const double T=FMath::Clamp(FVector2D::DotProduct(D,L.U)*L.Inv,0.,1.);
                Best=FMath::Min(Best,(D-T*L.U).SizeSquared());
            }
            Out.ClearCm=FMath::Min(Out.ClearCm,float(FMath::Sqrt(Best)-1930.));
        }
    };
    inline void Sample(double X,double Y,UHoeBiomeMap::FSample& Out)
    {
        static const FSurface Data(TEXT("WestSlope.bin"));
        Data.Apply(X,Y,Out);
    }
    inline void SampleRanges(double X,double Y,UHoeBiomeMap::FSample& Out)
    {
        static const FSurface Data(TEXT("WestRanges.bin"));
        Data.Apply(X,Y,Out);
    }
}
