{ Genera la placa EP1 (Rev 1.1) en un PcbDoc nuevo a partir de placa_ep1.txt, que escribe
  altium\generar_altium.py desde la placa de KiCad. Escribe un registro paso a paso y un reporte de
  todos los pads para verificar contra KiCad (altium\verificar_altium.py).
  Patrones de API tomados de los scripts oficiales de Altium (github.com/altium-designer-addons):
  cada primitiva de un componente va a la placa y al componente, con su mensaje de registro. }

Const
  CARPETA = 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\';

Var
  Log      : TStringList;
  Campos   : TStringList;
  Nombres  : TStringList;
  Redes    : TInterfaceList;
  Polis    : TInterfaceList;
  Board    : IPCB_Board;
  Comp     : IPCB_Component;
  NLinea   : Integer;

Procedure Escribir(S : String);
Begin
  Log.Add(S);
  Log.SaveToFile(CARPETA + 'pruebas\generar_log.txt');
End;

Procedure Partir(Linea : String);
Var
  P : Integer;
Begin
  Campos.Clear;
  P := Pos('|', Linea);
  While P > 0 Do
  Begin
    Campos.Add(Copy(Linea, 1, P - 1));
    Linea := Copy(Linea, P + 1, Length(Linea));
    P := Pos('|', Linea);
  End;
  Campos.Add(Linea);
End;

Function F(I : Integer) : String;
Begin
  Result := Campos.Strings[I];
End;

Function N(I : Integer) : Integer;
Begin
  Result := StrToInt(Campos.Strings[I]);
End;

Function Capa(S : String) : Integer;
Begin
  If S = 'T' Then Result := eTopLayer
  Else If S = 'B' Then Result := eBottomLayer
  Else If S = 'TO' Then Result := eTopOverlay
  Else If S = 'BO' Then Result := eBottomOverlay
  Else If S = 'M13' Then Result := eMechanical13
  Else If S = 'M15' Then Result := eMechanical15
  Else Result := eNoLayer;
End;

Function Red(Nombre : String) : IPCB_Net;
Var
  I : Integer;
Begin
  Result := Nil;
  If Nombre = '' Then Exit;
  I := Nombres.IndexOf(Nombre);
  If I >= 0 Then Result := Redes.Items[I]
  Else Escribir('AVISO: red desconocida ' + Nombre + ' (linea ' + IntToStr(NLinea) + ')');
End;

Procedure Registrar(O : IPCB_Primitive);
Begin
  Board.DispatchMessage(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, O.I_ObjectAddress);
End;

Procedure AlComponente(O : IPCB_Primitive);
Begin
  Board.AddPCBObject(O);
  Comp.AddPCBObject(O);
  Registrar(O);
End;

{ PAD|nombre|x|y|forma|sx|sy|radio%|agujero|metalizado|rot|red }
Procedure HacerPad;
Var
  Pad : IPCB_Pad;
  Sh  : Integer;
Begin
  If F(4) = 'S' Then Sh := eRectangular
  Else If F(4) = 'RR' Then Sh := eRoundedRectangular
  Else Sh := eRounded;
  Pad := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
  Pad.Mode := ePadMode_Simple;
  Pad.Layer := eMultiLayer;
  Pad.X := N(2);
  Pad.Y := N(3);
  Pad.TopShape := Sh;  Pad.MidShape := Sh;  Pad.BotShape := Sh;
  Pad.TopXSize := N(5);  Pad.TopYSize := N(6);
  Pad.MidXSize := N(5);  Pad.MidYSize := N(6);
  Pad.BotXSize := N(5);  Pad.BotYSize := N(6);
  If Sh = eRoundedRectangular Then
  Begin
    Pad.SetState_StackCRPctOnLayer(eTopLayer, N(7));
    Pad.SetState_StackCRPctOnLayer(eMidLayer1, N(7));
    Pad.SetState_StackCRPctOnLayer(eBottomLayer, N(7));
  End;
  Pad.HoleSize := N(8);
  Pad.Plated := (N(9) = 1);
  Pad.Rotation := N(10) / 1000;
  Pad.Name := F(1);
  If F(11) <> '' Then Pad.Net := Red(F(11));
  AlComponente(Pad);
End;

Function HacerPista(L, X1, Y1, X2, Y2, W : Integer) : IPCB_Track;
Var
  T : IPCB_Track;
Begin
  T := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
  T.Layer := L;
  T.X1 := X1;  T.Y1 := Y1;  T.X2 := X2;  T.Y2 := Y2;
  T.Width := W;
  Result := T;
End;

{ CARC|capa|cx|cy|r|a1|a2|ancho }
Function HacerArco : IPCB_Arc;
Var
  A : IPCB_Arc;
Begin
  A := PCBServer.PCBObjectFactory(eArcObject, eNoDimension, eCreate_Default);
  A.Layer := Capa(F(1));
  A.XCenter := N(2);
  A.YCenter := N(3);
  A.Radius := N(4);
  A.StartAngle := N(5) / 1000;
  A.EndAngle := N(6) / 1000;
  A.LineWidth := N(7);
  Result := A;
End;

{ CREG|capa|n|x|y|... }
Function HacerRegion(Primero : Integer) : IPCB_Region;
Var
  R : IPCB_Region;
  K : IPCB_Contour;
  I : Integer;
Begin
  R := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
  K := PCBServer.PCBContourFactory;
  For I := 0 To N(Primero) - 1 Do
    K.AddPoint(N(Primero + 1 + 2 * I), N(Primero + 2 + 2 * I));
  R.SetOutlineContour(K);
  Result := R;
End;

{ NAME|capa|texto|cx|cy|alto|trazo|rot|espejo|visible|alineacion|izq|der
  TXT y CTXT tienen los mismos campos. La caja de KiCad se reproduce midiendo un texto temporal identico
  (mismo texto, alto, trazo, rotacion y espejo) y la posicion se fija ANTES de agregar el texto a la placa.
  En la v2 se movia despues de registrarlo, sin BeginModify/EndModify, y el cambio se perdia (prueba5). }
Procedure Propiedades(T : IPCB_Text); Forward;

Var
  AX, AY : Integer;          { ancla calculada por Medir }

Procedure Medir;
Var
  M : IPCB_Text;
  R : TCoordRect;
Begin
  M := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  M.Text := F(2);
  Propiedades(M);
  Board.AddPCBObject(M);
  R := M.BoundingRectangle;
  If F(10) = 'left' Then AX := N(11) - (R.Left - M.XLocation)
  Else If F(10) = 'right' Then AX := N(12) - (R.Right - M.XLocation)
  Else AX := N(3) - ((R.Left + R.Right) Div 2 - M.XLocation);
  AY := N(4) - ((R.Bottom + R.Top) Div 2 - M.YLocation);
  Board.RemovePCBObject(M);
End;

Procedure Propiedades(T : IPCB_Text);
Begin
  T.Layer := Capa(F(1));
  T.UseTTFonts := False;
  T.Size := N(5);
  T.Width := N(6);
  T.Rotation := N(7) / 1000;
  T.MirrorFlag := (N(8) = 1);
  T.XLocation := N(3);
  T.YLocation := N(4);
End;

Procedure HacerTexto(EnComponente : Boolean);
Var
  T : IPCB_Text;
Begin
  If N(9) = 0 Then Exit;
  Medir;
  T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  T.Text := F(2);
  Propiedades(T);
  T.XLocation := AX;
  T.YLocation := AY;
  If EnComponente Then AlComponente(T)
  Else Begin Board.AddPCBObject(T); Registrar(T); End;
End;

Procedure HacerNombre;
Var
  T : IPCB_Text;
Begin
  Medir;
  Comp.NameAutoPosition := eAutoPos_Manual;
  T := Comp.Name;
  T.BeginModify;
  Propiedades(T);
  T.XLocation := AX;
  T.YLocation := AY;
  T.EndModify;
  T.GraphicallyInvalidate;
  Comp.NameOn := (N(9) = 1);
End;

{ COMP|ref|patron|x|y|valor|descripcion }
Procedure HacerComponente;
Begin
  Comp := PCBServer.PCBObjectFactory(eComponentObject, eNoDimension, eCreate_Default);
  Comp.Layer := eTopLayer;
  Comp.X := N(3);
  Comp.Y := N(4);
  Comp.Pattern := F(2);
  Comp.SourceDesignator := F(1);
  Comp.SourceFootprintLibrary := 'EP1_disparo.PcbLib';
  Comp.FootprintDescription := F(6);
  Comp.Name.Text := F(1);
  Comp.Comment.Text := F(5);
  Comp.CommentOn := False;
  Board.AddPCBObject(Comp);
End;

{ POLY|capa|red|ancho_minimo|n|x|y|... }
Procedure HacerPoligono;
Var
  P   : IPCB_Polygon;
  Seg : TPolySegment;
  I, K : Integer;
Begin
  P := PCBServer.PCBObjectFactory(ePolyObject, eNoDimension, eCreate_Default);
  P.Layer := Capa(F(1));
  P.PolyHatchStyle := ePolySolid;
  P.PourOver := ePolygonPourOver_SameNet;
  P.RemoveDead := True;
  P.RemoveNarrowNecks := True;
  P.NeckWidthThreshold := N(3);
  P.Net := Red(F(2));
  K := N(4);
  P.PointCount := K;
  For I := 0 To K Do
  Begin
    Seg := TPolySegment;
    Seg.Kind := ePolySegmentLine;
    Seg.vx := N(5 + 2 * (I Mod K));
    Seg.vy := N(6 + 2 * (I Mod K));
    P.Segments[I] := Seg;
  End;
  Board.AddPCBObject(P);
  Registrar(P);
  Polis.Add(P);
End;

{ OUTLINE|n seguido de n lineas OSEG|L|x|y o OSEG|A|x|y|cx|cy|r|a1|a2 }
Procedure HacerContorno(Lineas : TStringList; Var I : Integer);
Var
  K, J : Integer;
  Seg  : TPolySegment;
Begin
  K := N(1);
  Board.BoardOutline.PointCount := K;
  For J := 0 To K Do
  Begin
    Partir(Lineas.Strings[I + 1 + (J Mod K)]);
    Seg := TPolySegment;
    Seg.vx := N(2);
    Seg.vy := N(3);
    If F(1) = 'A' Then
    Begin
      Seg.Kind := ePolySegmentArc;
      Seg.cx := N(4);
      Seg.cy := N(5);
      Seg.Radius := N(6);
      Seg.Angle1 := N(7) / 1000;
      Seg.Angle2 := N(8) / 1000;
    End
    Else Seg.Kind := ePolySegmentLine;
    Board.BoardOutline.Segments[J] := Seg;
  End;
  I := I + K;
  Board.BoardOutline.Invalidate;
  Board.BoardOutline.Rebuild;
  Board.BoardOutline.Validate;
End;

Procedure Reporte;
Var
  It  : IPCB_BoardIterator;
  O   : IPCB_Primitive;
  Rep : TStringList;
  S   : String;
  I   : Integer;
  GIt : IPCB_GroupIterator;
  P   : IPCB_Polygon;
  NR  : Integer;
Begin
  Rep := TStringList.Create;
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(ePadObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  O := It.FirstPCBObject;
  While O <> Nil Do
  Begin
    If O.InComponent Then S := O.Component.Name.Text Else S := '?';
    If O.InNet Then S := S + '|' + O.Name + '|' + O.Net.Name Else S := S + '|' + O.Name + '|';
    Rep.Add('PAD|' + S + '|' + IntToStr(O.X) + '|' + IntToStr(O.Y) + '|' + IntToStr(O.HoleSize) + '|' +
            IntToStr(O.TopXSize) + '|' + IntToStr(O.TopYSize) + '|' + IntToStr(O.TopShape) + '|' +
            FloatToStr(O.Rotation) + '|' + BoolToStr(O.Plated));
    O := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);
  For I := 0 To Polis.Count - 1 Do
  Begin
    P := Polis.Items[I];
    NR := 0;
    GIt := P.GroupIterator_Create;
    GIt.AddFilter_ObjectSet(MkSet(eRegionObject));
    O := GIt.FirstPCBObject;
    While O <> Nil Do
    Begin
      Inc(NR);
      O := GIt.NextPCBObject;
    End;
    P.GroupIterator_Destroy(GIt);
    Rep.Add('POLY|' + P.Net.Name + '|' + IntToStr(P.Layer) + '|regiones=' + IntToStr(NR));
  End;
  { textos visibles (libres, de componente y designadores): caja final }
  It := Board.BoardIterator_Create;
  It.AddFilter_ObjectSet(MkSet(eTextObject));
  It.AddFilter_LayerSet(AllLayers);
  It.AddFilter_Method(eProcessAll);
  O := It.FirstPCBObject;
  While O <> Nil Do
  Begin
    If (O.Layer = eTopOverlay) Or (O.Layer = eBottomOverlay) Then
    Begin
      If O.InComponent Then S := O.Component.Name.Text Else S := '';
      Rep.Add('TXT|' + O.Text + '|' + S + '|' + IntToStr(O.Layer) + '|' +
              IntToStr((O.BoundingRectangle.Left + O.BoundingRectangle.Right) Div 2) + '|' +
              IntToStr((O.BoundingRectangle.Bottom + O.BoundingRectangle.Top) Div 2) + '|' +
              IntToStr(O.BoundingRectangle.Left) + '|' + IntToStr(O.BoundingRectangle.Right) + '|' +
              IntToStr(O.XLocation) + '|' + IntToStr(O.YLocation));
    End;
    O := It.NextPCBObject;
  End;
  Board.BoardIterator_Destroy(It);
  Rep.SaveToFile(CARPETA + 'pruebas\reporte_altium.txt');
  Escribir('reporte: ' + IntToStr(Rep.Count) + ' lineas');
End;

Procedure GenerarEP1;
Var
  Lineas : TStringList;
  I, J   : Integer;
  Doc    : IServerDocument;
  Cmd    : String;
  R      : IPCB_Region;
  P      : IPCB_Polygon;
  T      : IPCB_Track;
  V      : IPCB_Via;
  Net    : IPCB_Net;
  Cls    : IPCB_ObjectClass;
  Cnt    : Integer;
Begin
  Log := TStringList.Create;
  Campos := TStringList.Create;
  Nombres := TStringList.Create;
  Redes := CreateObject(TInterfaceList);
  Polis := CreateObject(TInterfaceList);
  Escribir('inicio');
  Lineas := TStringList.Create;
  Lineas.LoadFromFile(CARPETA + 'placa_ep1.txt');
  Escribir('ordenes: ' + IntToStr(Lineas.Count));

  Doc := Client.OpenNewDocument('PCB', CARPETA + 'EP1_disparo.PcbDoc', '', False);
  Client.ShowDocument(Doc);
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR: sin placa'); Exit; End;
  Escribir('placa: ' + Board.FileName);
  PCBServer.PreProcess;
  Cnt := 0;
  I := 0;
  While I < Lineas.Count Do
  Begin
    NLinea := I + 1;
    If (Length(Lineas.Strings[I]) > 0) And (Copy(Lineas.Strings[I], 1, 1) <> '#') Then
    Begin
      Partir(Lineas.Strings[I]);
      Cmd := F(0);
      If Cmd = 'ORIGEN' Then
      Begin
        Board.XOrigin := N(1);
        Board.YOrigin := N(2);
      End
      Else If Cmd = 'NET' Then
      Begin
        Net := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
        Net.Name := F(1);
        Board.AddPCBObject(Net);
        Nombres.Add(F(1));
        Redes.Add(Net);
      End
      Else If Cmd = 'OUTLINE' Then HacerContorno(Lineas, I)
      Else If Cmd = 'BCUT' Then
      Begin
        R := HacerRegion(1);
        R.Layer := eMultiLayer;
        R.Kind := eRegionKind_BoardCutout;
        Board.AddPCBObject(R);
        Registrar(R);
      End
      Else If Cmd = 'COMP' Then HacerComponente
      Else If Cmd = 'PAD' Then HacerPad
      Else If Cmd = 'CTRK' Then AlComponente(HacerPista(Capa(F(1)), N(2), N(3), N(4), N(5), N(6)))
      Else If Cmd = 'CARC' Then AlComponente(HacerArco)
      Else If Cmd = 'CREG' Then
      Begin
        R := HacerRegion(2);
        R.Layer := Capa(F(1));
        AlComponente(R);
      End
      Else If Cmd = 'ROT' Then Comp.Rotation := N(1) / 1000000
      Else If Cmd = 'CLASS' Then
      Begin
        Cls := PCBServer.PCBClassFactoryByClassMember(eClassMemberKind_Net);
        Cls.SuperClass := False;
        Cls.Name := F(1);
        For J := 0 To N(2) - 1 Do Cls.AddMemberByName(F(3 + J));
        Board.AddPCBObject(Cls);
        Escribir('clase ' + F(1) + ': ' + IntToStr(N(2)) + ' redes');
      End
      Else If Cmd = 'NAME' Then HacerNombre
      Else If Cmd = 'CTXT' Then HacerTexto(True)
      Else If Cmd = 'ENDCOMP' Then
      Begin
        Comp.GraphicallyInvalidate;
        Inc(Cnt);
      End
      Else If Cmd = 'TRK' Then
      Begin
        T := HacerPista(Capa(F(1)), N(2), N(3), N(4), N(5), N(6));
        T.Net := Red(F(7));
        Board.AddPCBObject(T);
        Registrar(T);
      End
      Else If Cmd = 'VIA' Then
      Begin
        V := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
        V.X := N(1);  V.Y := N(2);
        V.Size := N(3);  V.HoleSize := N(4);
        V.LowLayer := eBottomLayer;  V.HighLayer := eTopLayer;
        V.Net := Red(F(5));
        V.IsTenting_Top := (N(6) = 1);
        V.IsTenting_Bottom := (N(6) = 1);
        Board.AddPCBObject(V);
        Registrar(V);
      End
      Else If Cmd = 'POLY' Then HacerPoligono
      Else If Cmd = 'PCUT' Then
      Begin
        R := HacerRegion(3);
        R.Layer := Capa(F(1));
        R.Kind := eRegionKind_Cutout;
        R.Name := F(2);
        Board.AddPCBObject(R);
        Registrar(R);
      End
      Else If Cmd = 'STRK' Then
      Begin
        T := HacerPista(Capa(F(1)), N(2), N(3), N(4), N(5), N(6));
        Board.AddPCBObject(T);
        Registrar(T);
      End
      Else If Cmd = 'TXT' Then HacerTexto(False)
      Else If Cmd = 'FIN' Then Escribir('ordenes leidas; componentes=' + IntToStr(Cnt))
      Else Escribir('AVISO: orden desconocida ' + Cmd + ' (linea ' + IntToStr(NLinea) + ')');
    End;
    Inc(I);
    If (I Mod 500) = 0 Then Escribir('linea ' + IntToStr(I));
  End;
  PCBServer.PostProcess;
  Escribir('vertiendo ' + IntToStr(Polis.Count) + ' poligonos');
  For J := 0 To Polis.Count - 1 Do
  Begin
    P := Polis.Items[J];
    P.BeginModify;
    P.Rebuild;
    P.EndModify;
    P.GraphicallyInvalidate;
  End;
  Board.ViewManager_FullUpdate;
  Reporte;
  Escribir('guardando');
  ResetParameters;
  AddStringParameter('ObjectKind', 'FocusedDocument');
  RunProcess('WorkspaceManager:SaveObject');
  Escribir('fin');
End;
