{ Registra las reglas de la placa activa (evidencia de la importacion de EP1_reglas.RUL), vuelve a verter
  todos los poligonos con esas reglas y guarda.
  Patron del script oficial PolygonBenchmark: BeginModify, Rebuild, EndModify, GraphicallyInvalidate. }

Var
  Log : TStringList;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile('C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\vertir_log.txt');
End;

Procedure Reglas(Board : IPCB_Board);
Var
  It : IPCB_BoardIterator;
  R  : IPCB_Rule;
  S  : String;
  N  : Integer;
Begin
  N := 0;
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(eRuleObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  R := It.FirstPCBObject;
  While R <> Nil Do
  Begin
    Inc(N);
    S := 'regla ' + R.Name + ' | ' + R.Scope1Expression + ' | ' + R.Scope2Expression;
    If R.RuleKind = eRule_Clearance Then S := S + ' | gap ' + FloatToStr(CoordToMMs(R.Gap)) + ' mm';
    If Not R.Enabled Then S := S + ' | DESACTIVADA';
    Escribir(S);
    R := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);
  Escribir('reglas: ' + IntToStr(N));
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
  Red   : String;
Begin
  Log := TStringList.Create;
  Escribir('inicio ' + TimeToStr(Now));
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR sin placa'); Exit; End;
  Escribir('placa ' + Board.FileName);
  Reglas(Board);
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
  Escribir('poligonos: ' + IntToStr(Lista.Count));
  PCBServer.PreProcess;
  For I := 0 To Lista.Count - 1 Do
  Begin
    P := Lista.Items[I];
    If P.Net <> Nil Then Red := P.Net.Name Else Red := '(sin red)';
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
    Escribir('poligono ' + Red + ' capa ' + Layer2String(P.Layer) + ': ' + IntToStr(N) + ' regiones ' + TimeToStr(Now));
  End;
  PCBServer.PostProcess;
  Board.ViewManager_FullUpdate;
  ResetParameters;
  AddStringParameter('ObjectKind', 'FocusedDocument');
  RunProcess('WorkspaceManager:SaveObject');
  Escribir('fin ' + TimeToStr(Now));
End;
