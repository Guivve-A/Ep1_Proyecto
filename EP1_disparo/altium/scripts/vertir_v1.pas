{ Vuelve a verter todos los poligonos de la placa activa (despues de importar las reglas) y guarda.
  Patron del script oficial PolygonBenchmark: BeginModify, Rebuild, EndModify, GraphicallyInvalidate. }

Var
  Log : TStringList;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile('C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\vertir_log.txt');
End;

Procedure Vertir;
Var
  Board : IPCB_Board;
  It    : IPCB_BoardIterator;
  GIt   : IPCB_GroupIterator;
  P     : IPCB_Polygon;
  O     : IPCB_Primitive;
  Lista : TInterfaceList;
  I, N  : Integer;
Begin
  Log := TStringList.Create;
  Escribir('inicio');
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR sin placa'); Exit; End;
  Escribir('placa ' + Board.FileName);
  Lista := CreateObject(TInterfaceList);
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(ePolyObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  P := It.FirstPCBObject;
  While P <> Nil Do
  Begin
    Lista.Add(P);
    P := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);
  PCBServer.PreProcess;
  For I := 0 To Lista.Count - 1 Do
  Begin
    P := Lista.Items[I];
    P.BeginModify;
    P.Rebuild;
    P.EndModify;
    P.GraphicallyInvalidate;
    N := 0;
    GIt := P.GroupIterator_Create;
    GIt.AddFilter_ObjectSet(MkSet(eRegionObject));
    O := GIt.FirstPCBObject;
    While O <> Nil Do
    Begin
      Inc(N);
      O := GIt.NextPCBObject;
    End;
    P.GroupIterator_Destroy(GIt);
    Escribir('poligono ' + P.Net.Name + ' capa ' + IntToStr(P.Layer) + ': ' + IntToStr(N) + ' regiones');
  End;
  PCBServer.PostProcess;
  Board.ViewManager_FullUpdate;
  ResetParameters;
  AddStringParameter('ObjectKind', 'FocusedDocument');
  RunProcess('WorkspaceManager:SaveObject');
  Escribir('fin');
End;
