{ Prueba 2: termina la prueba 1 sobre el documento abierto prueba1.PcbDoc. Mide paso a paso
  PostProcess, refresco, vertido del poligono y guardado (WorkspaceManager:SaveObject). }

Var
  Log : TStringList;
  RutaLog : String;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile(RutaLog);
End;

Function Mm(C : Integer) : String;
Begin
  Result := FloatToStr(CoordToMMs(C));
End;

Function Contar(Board : IPCB_Board; Tipo : Integer) : Integer;
Var
  It : IPCB_BoardIterator;
  O  : IPCB_Primitive;
Begin
  Result := 0;
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(Tipo));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  O := It.FirstPCBObject;
  While O <> Nil Do
  Begin
    Inc(Result);
    O := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);
End;

Procedure Prueba2;
Var
  Board : IPCB_Board;
  It    : IPCB_BoardIterator;
  GIt   : IPCB_GroupIterator;
  Poly  : IPCB_Polygon;
  O     : IPCB_Primitive;
  N     : Integer;
  Ruta  : String;
Begin
  Log := TStringList.Create;
  RutaLog := 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba2_log.txt';
  Ruta := 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba1.PcbDoc';
  Escribir('inicio');
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR: no hay placa activa'); Exit; End;
  Escribir('placa: ' + Board.FileName);
  Escribir('pads=' + IntToStr(Contar(Board, ePadObject)) + ' componentes=' + IntToStr(Contar(Board, eComponentObject)) +
           ' poligonos=' + IntToStr(Contar(Board, ePolyObject)) + ' regiones=' + IntToStr(Contar(Board, eRegionObject)) +
           ' pistas=' + IntToStr(Contar(Board, eTrackObject)) + ' vias=' + IntToStr(Contar(Board, eViaObject)));

  PCBServer.PostProcess;
  Escribir('PostProcess ok');

  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(ePolyObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  Poly := It.FirstPCBObject;
  Board.BoardIterator_Destroy(It);
  If Poly <> Nil Then
  Begin
    Escribir('poligono: Poured=' + BoolToStr(Poly.Poured) + ' red=' + Poly.Net.Name);
    PCBServer.PreProcess;
    Poly.BeginModify;
    Poly.Poured := True;
    Poly.Rebuild;
    Poly.EndModify;
    Poly.GraphicallyInvalidate;
    PCBServer.PostProcess;
    N := 0;
    GIt := Poly.GroupIterator_Create;
    GIt.AddFilter_ObjectSet(MkSet(eRegionObject, eTrackObject, eArcObject));
    O := GIt.FirstPCBObject;
    While O <> Nil Do
    Begin
      Inc(N);
      If O.ObjectId = eRegionObject Then Escribir('  region del vertido: area=' + FloatToStr(O.Area) + ' huecos=' + IntToStr(O.HoleCount));
      O := GIt.NextPCBObject;
    End;
    Poly.GroupIterator_Destroy(GIt);
    Escribir('poligono tras Rebuild: Poured=' + BoolToStr(Poly.Poured) + ' primitivas=' + IntToStr(N));
  End;

  Board.ViewManager_FullUpdate;
  Escribir('FullUpdate ok');

  ResetParameters;
  AddStringParameter('ObjectKind', 'FocusedDocument');
  RunProcess('WorkspaceManager:SaveObject');
  Escribir('SaveObject ejecutado; existe=' + BoolToStr(FileExists(Ruta)));
  Escribir('fin');
End;
