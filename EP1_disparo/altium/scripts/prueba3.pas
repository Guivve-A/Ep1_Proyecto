{ Prueba 3: registro de pads en componentes de placa (placa + componente), vertido de poligono con
  registro, texto justificado al centro, clase de red y listado de las reglas por defecto. }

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

Procedure Registrar(Board : IPCB_Board; O : IPCB_Primitive);
Begin
  Board.DispatchMessage(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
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

Function NuevoPad(X, Y : Double; Nombre : String; Forma : Integer) : IPCB_Pad;
Var
  Pad : IPCB_Pad;
Begin
  Pad := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
  Pad.Mode := ePadMode_Simple;
  Pad.Layer := eMultiLayer;
  Pad.X := MMsToCoord(X);
  Pad.Y := MMsToCoord(Y);
  Pad.TopShape := Forma;  Pad.MidShape := Forma;  Pad.BotShape := Forma;
  Pad.TopXSize := MMsToCoord(1.6);  Pad.TopYSize := MMsToCoord(1.6);
  Pad.MidXSize := MMsToCoord(1.6);  Pad.MidYSize := MMsToCoord(1.6);
  Pad.BotXSize := MMsToCoord(1.6);  Pad.BotYSize := MMsToCoord(1.6);
  Pad.HoleSize := MMsToCoord(0.8);
  Pad.Plated := True;
  Pad.Name := Nombre;
  Result := Pad;
End;

Procedure Prueba3;
Var
  Doc   : IServerDocument;
  Board : IPCB_Board;
  Net   : IPCB_Net;
  Comp  : IPCB_Component;
  Pad   : IPCB_Pad;
  Poly  : IPCB_Polygon;
  Seg   : TPolySegment;
  Txt   : IPCB_Text;
  Cls   : IPCB_ObjectClass;
  Rule  : IPCB_Rule;
  It    : IPCB_BoardIterator;
  GIt   : IPCB_GroupIterator;
  O     : IPCB_Primitive;
  R     : TCoordRect;
  I, N  : Integer;
Begin
  Log := TStringList.Create;
  RutaLog := 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba3_log.txt';
  Escribir('inicio');
  Doc := Client.OpenNewDocument('PCB', 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba3.PcbDoc', '', False);
  Client.ShowDocument(Doc);
  Board := PCBServer.GetCurrentPCBBoard;
  Escribir('placa: ' + Board.FileName);

  { reglas por defecto }
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(eRuleObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  Rule := It.FirstPCBObject;
  While Rule <> Nil Do
  Begin
    Escribir('regla kind=' + IntToStr(Rule.RuleKind) + ' nombre=' + Rule.Name + ' prioridad=' + IntToStr(Rule.Priority) +
             ' | ' + Rule.Descriptor + ' | ' + Rule.Scope1Expression + ' | ' + Rule.Scope2Expression);
    Rule := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);

  PCBServer.PreProcess;
  Net := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
  Net.Name := 'GND';
  Board.AddPCBObject(Net);

  { clase de red }
  Cls := PCBServer.PCBClassFactoryByClassMember(eClassMemberKind_Net);
  Cls.SuperClass := False;
  Cls.Name := 'POWER';
  Cls.AddMemberByName('GND');
  Board.AddPCBObject(Cls);
  Escribir('clase creada: ' + Cls.Name + ' miembros GND=' + BoolToStr(Cls.IsMember(Net)));

  { componente: pad a la placa y luego al componente }
  Comp := PCBServer.PCBObjectFactory(eComponentObject, eNoDimension, eCreate_Default);
  Comp.Layer := eTopLayer;
  Comp.X := MMsToCoord(50);
  Comp.Y := MMsToCoord(50);
  Comp.Pattern := 'PRUEBA_2PAD';
  Board.AddPCBObject(Comp);
  Pad := NuevoPad(50, 50, '1', eRectangular);
  Pad.Net := Net;
  Board.AddPCBObject(Pad);
  Comp.AddPCBObject(Pad);
  Registrar(Board, Pad);
  Pad := NuevoPad(60, 50, '2', eRounded);
  Board.AddPCBObject(Pad);
  Comp.AddPCBObject(Pad);
  Registrar(Board, Pad);
  Comp.Name.Text := 'R1';
  Comp.Comment.Text := '1k';
  Comp.Rotation := 90;
  Escribir('pads en la placa=' + IntToStr(Contar(Board, ePadObject)));

  { poligono con registro }
  Poly := PCBServer.PCBObjectFactory(ePolyObject, eNoDimension, eCreate_Default);
  Poly.Layer := eBottomLayer;
  Poly.PolyHatchStyle := ePolySolid;
  Poly.PourOver := ePolygonPourOver_SameNet;
  Poly.RemoveDead := True;
  Poly.Net := Net;
  Poly.PointCount := 4;
  For I := 0 To 4 Do
  Begin
    Seg := TPolySegment;
    Seg.Kind := ePolySegmentLine;
    If (I = 0) Or (I = 3) Or (I = 4) Then Seg.vx := MMsToCoord(40) Else Seg.vx := MMsToCoord(70);
    If (I = 0) Or (I = 1) Or (I = 4) Then Seg.vy := MMsToCoord(40) Else Seg.vy := MMsToCoord(70);
    Poly.Segments[I] := Seg;
  End;
  Board.AddPCBObject(Poly);
  Registrar(Board, Poly);
  Poly.BeginModify;
  Poly.Rebuild;
  Poly.EndModify;
  N := 0;
  GIt := Poly.GroupIterator_Create;
  GIt.AddFilter_ObjectSet(MkSet(eRegionObject));
  O := GIt.FirstPCBObject;
  While O <> Nil Do
  Begin
    Inc(N);
    Escribir('  region vertida: area mm2=' + FloatToStr(O.Area / (MMsToCoord(1) * MMsToCoord(1))) + ' huecos=' + IntToStr(O.HoleCount));
    O := GIt.NextPCBObject;
  End;
  Poly.GroupIterator_Destroy(GIt);
  Escribir('poligono: regiones=' + IntToStr(N) + ' Poured=' + BoolToStr(Poly.Poured));

  { texto centrado en (30,70) }
  Txt := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  Txt.Layer := eTopOverlay;
  Txt.Text := 'CENTRADO';
  Txt.Size := MMsToCoord(1.0);
  Txt.Width := MMsToCoord(0.15);
  Txt.XLocation := MMsToCoord(30);
  Txt.YLocation := MMsToCoord(70);
  Txt.TTFInvertedTextJustify := eAutoPos_CenterCenter;
  Txt.SnapPointX := MMsToCoord(30);
  Txt.SnapPointY := MMsToCoord(70);
  Board.AddPCBObject(Txt);
  Registrar(Board, Txt);
  R := Txt.BoundingRectangle;
  Escribir('texto centrado bbox: ' + Mm(R.Left) + ' ' + Mm(R.Bottom) + ' ' + Mm(R.Right) + ' ' + Mm(R.Top) +
           ' loc=' + Mm(Txt.XLocation) + ',' + Mm(Txt.YLocation));

  PCBServer.PostProcess;
  Board.ViewManager_FullUpdate;
  Escribir('fin');
End;
