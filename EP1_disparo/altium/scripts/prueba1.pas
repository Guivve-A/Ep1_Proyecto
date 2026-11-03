{ Prueba de humo de la API de PCB de Altium para el generador de EP1 (2026-10-31).
  Crea un PcbDoc nuevo en altium\pruebas y registra en prueba1_log.txt lo que pasa en cada paso:
  componente con pads rotado, pista, via, poligono con recorte, recorte de placa, contorno con arcos
  y texto. No toca ningun documento abierto. }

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

Procedure ListarPads(Comp : IPCB_Component);
Var
  It : IPCB_GroupIterator;
  P  : IPCB_Primitive;
Begin
  It := Comp.GroupIterator_Create;
  It.AddFilter_ObjectSet(MkSet(ePadObject));
  P := It.FirstPCBObject;
  While P <> Nil Do
  Begin
    Escribir('  pad ' + P.Name + ' x=' + Mm(P.X) + ' y=' + Mm(P.Y) + ' rot=' + FloatToStr(P.Rotation));
    P := It.NextPCBObject;
  End;
  Comp.GroupIterator_Destroy(It);
End;

Function NuevoPad(X, Y : Double; Nombre : String; Forma : Integer; Net : IPCB_Net) : IPCB_Pad;
Var
  Pad : IPCB_Pad;
Begin
  Pad := PCBServer.PCBObjectFactory(ePadObject, eNoDimension, eCreate_Default);
  Pad.Mode := ePadMode_Simple;
  Pad.Layer := eMultiLayer;
  Pad.X := MMsToCoord(X);
  Pad.Y := MMsToCoord(Y);
  Pad.TopShape := Forma;
  Pad.MidShape := Forma;
  Pad.BotShape := Forma;
  Pad.TopXSize := MMsToCoord(1.6);
  Pad.TopYSize := MMsToCoord(1.6);
  Pad.MidXSize := MMsToCoord(1.6);
  Pad.MidYSize := MMsToCoord(1.6);
  Pad.BotXSize := MMsToCoord(1.6);
  Pad.BotYSize := MMsToCoord(1.6);
  Pad.HoleSize := MMsToCoord(0.8);
  Pad.Plated := True;
  Pad.Name := Nombre;
  If Net <> Nil Then Pad.Net := Net;
  Result := Pad;
End;

Procedure Prueba1;
Var
  Doc   : IServerDocument;
  Board : IPCB_Board;
  Net   : IPCB_Net;
  Comp  : IPCB_Component;
  Pad   : IPCB_Pad;
  Track : IPCB_Track;
  Via   : IPCB_Via;
  Poly  : IPCB_Polygon;
  Seg   : TPolySegment;
  Reg   : IPCB_Region;
  Cont  : IPCB_Contour;
  Txt   : IPCB_Text;
  R     : TCoordRect;
  I     : Integer;
  Ang   : Double;
  Ok    : Boolean;
  Ruta  : String;
Begin
  Log := TStringList.Create;
  RutaLog := 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba1_log.txt';
  Ruta := 'C:\Users\guill\Downloads\EP1\PRACTICO\proyecto\EP1_disparo\altium\pruebas\prueba1.PcbDoc';
  Escribir('inicio');

  Doc := Client.OpenNewDocument('PCB', Ruta, '', False);
  If Doc = Nil Then Begin Escribir('ERROR: OpenNewDocument devolvio Nil'); Exit; End;
  Client.ShowDocument(Doc);
  Board := PCBServer.GetCurrentPCBBoard;
  If Board = Nil Then Begin Escribir('ERROR: GetCurrentPCBBoard Nil'); Exit; End;
  Escribir('board: ' + Board.FileName + ' origen=' + Mm(Board.XOrigin) + ',' + Mm(Board.YOrigin));
  R := Board.BoardOutline.BoundingRectangle;
  Escribir('contorno inicial: ' + Mm(R.Left) + ' ' + Mm(R.Bottom) + ' ' + Mm(R.Right) + ' ' + Mm(R.Top));

  PCBServer.PreProcess;

  Net := PCBServer.PCBObjectFactory(eNetObject, eNoDimension, eCreate_Default);
  Net.Name := 'N1';
  Board.AddPCBObject(Net);
  Escribir('red creada: ' + Net.Name);

  { componente: pads en orientacion canonica alrededor del origen (50,50), luego rotar 90 }
  Comp := PCBServer.PCBObjectFactory(eComponentObject, eNoDimension, eCreate_Default);
  Comp.Layer := eTopLayer;
  Comp.X := MMsToCoord(50);
  Comp.Y := MMsToCoord(50);
  Comp.Pattern := 'PRUEBA_2PAD';
  Board.AddPCBObject(Comp);
  Pad := NuevoPad(50, 50, '1', eRectangular, Net);
  Comp.AddPCBObject(Pad);
  PCBServer.SendMessageToRobots(Comp.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Pad.I_ObjectAddress);
  Pad := NuevoPad(60, 50, '2', eRounded, Nil);
  Comp.AddPCBObject(Pad);
  PCBServer.SendMessageToRobots(Comp.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Pad.I_ObjectAddress);
  Track := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
  Track.X1 := MMsToCoord(52); Track.Y1 := MMsToCoord(51.5);
  Track.X2 := MMsToCoord(58); Track.Y2 := MMsToCoord(51.5);
  Track.Width := MMsToCoord(0.12);
  Track.Layer := eTopOverlay;
  Comp.AddPCBObject(Track);
  PCBServer.SendMessageToRobots(Comp.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Track.I_ObjectAddress);
  Comp.Name.Text := 'R1';
  Comp.SourceDesignator := 'R1';
  Comp.Comment.Text := '1k';
  Escribir('componente antes de rotar: x=' + Mm(Comp.X) + ' y=' + Mm(Comp.Y) + ' rot=' + FloatToStr(Comp.Rotation));
  ListarPads(Comp);
  Comp.Rotation := 90;
  Escribir('componente despues de Rotation:=90: x=' + Mm(Comp.X) + ' y=' + Mm(Comp.Y) + ' rot=' + FloatToStr(Comp.Rotation));
  ListarPads(Comp);

  { pista y via con red }
  Track := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
  Track.X1 := MMsToCoord(30); Track.Y1 := MMsToCoord(30);
  Track.X2 := MMsToCoord(40); Track.Y2 := MMsToCoord(30);
  Track.Width := MMsToCoord(0.5);
  Track.Layer := eTopLayer;
  Track.Net := Net;
  Board.AddPCBObject(Track);
  Via := PCBServer.PCBObjectFactory(eViaObject, eNoDimension, eCreate_Default);
  Via.X := MMsToCoord(40); Via.Y := MMsToCoord(30);
  Via.Size := MMsToCoord(0.8); Via.HoleSize := MMsToCoord(0.4);
  Via.LowLayer := eBottomLayer; Via.HighLayer := eTopLayer;
  Via.Net := Net;
  Via.IsTenting_Top := True; Via.IsTenting_Bottom := True;
  Board.AddPCBObject(Via);
  Escribir('via: d=' + Mm(Via.Size) + ' agujero=' + Mm(Via.HoleSize) + ' red=' + Via.Net.Name);

  { poligono rectangular en la capa inferior }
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
    If (I = 0) Or (I = 3) Or (I = 4) Then Seg.vx := MMsToCoord(70) Else Seg.vx := MMsToCoord(90);
    If (I = 0) Or (I = 1) Or (I = 4) Then Seg.vy := MMsToCoord(40) Else Seg.vy := MMsToCoord(60);
    Poly.Segments[I] := Seg;
  End;
  Board.AddPCBObject(Poly);
  Poly.Rebuild;
  Escribir('poligono: puntos=' + IntToStr(Poly.PointCount) + ' area=' + FloatToStr(Poly.AreaSize));

  { recorte de poligono: 32-gono r=3 en (80,50) }
  Reg := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
  Cont := PCBServer.PCBContourFactory;
  For I := 0 To 31 Do
  Begin
    Ang := 2 * Pi * I / 32;
    Cont.AddPoint(MMsToCoord(80 + 3 * Cos(Ang)), MMsToCoord(50 + 3 * Sin(Ang)));
  End;
  Reg.SetOutlineContour(Cont);
  Reg.Layer := eBottomLayer;
  Reg.Kind := eRegionKind_Cutout;
  Board.AddPCBObject(Reg);
  Poly.Rebuild;
  Escribir('recorte: kind=' + IntToStr(Reg.Kind) + ' area region=' + FloatToStr(Reg.Area) + ' area poligono=' + FloatToStr(Poly.AreaSize));

  { recorte de placa 2 x 6 mm }
  Reg := PCBServer.PCBObjectFactory(eRegionObject, eNoDimension, eCreate_Default);
  Cont := PCBServer.PCBContourFactory;
  Cont.AddPoint(MMsToCoord(99), MMsToCoord(47));
  Cont.AddPoint(MMsToCoord(101), MMsToCoord(47));
  Cont.AddPoint(MMsToCoord(101), MMsToCoord(53));
  Cont.AddPoint(MMsToCoord(99), MMsToCoord(53));
  Reg.SetOutlineContour(Cont);
  Reg.Layer := eMultiLayer;
  Reg.Kind := eRegionKind_BoardCutout;
  Board.AddPCBObject(Reg);
  Escribir('recorte de placa: kind=' + IntToStr(Reg.Kind) + ' capa=' + IntToStr(Reg.Layer));

  { contorno de la placa con esquinas redondeadas (lineas y arcos) }
  Board.BoardOutline.PointCount := 8;
  For I := 0 To 8 Do
  Begin
    Seg := TPolySegment;
    Case I Of
      0, 8: Begin Seg.Kind := ePolySegmentLine; Seg.vx := MMsToCoord(22); Seg.vy := MMsToCoord(20); End;
      1: Begin Seg.Kind := ePolySegmentArc; Seg.vx := MMsToCoord(118); Seg.vy := MMsToCoord(20);
                Seg.cx := MMsToCoord(118); Seg.cy := MMsToCoord(22); Seg.Radius := MMsToCoord(2);
                Seg.Angle1 := 270; Seg.Angle2 := 360; End;
      2: Begin Seg.Kind := ePolySegmentLine; Seg.vx := MMsToCoord(120); Seg.vy := MMsToCoord(22); End;
      3: Begin Seg.Kind := ePolySegmentArc; Seg.vx := MMsToCoord(120); Seg.vy := MMsToCoord(78);
                Seg.cx := MMsToCoord(118); Seg.cy := MMsToCoord(78); Seg.Radius := MMsToCoord(2);
                Seg.Angle1 := 0; Seg.Angle2 := 90; End;
      4: Begin Seg.Kind := ePolySegmentLine; Seg.vx := MMsToCoord(118); Seg.vy := MMsToCoord(80); End;
      5: Begin Seg.Kind := ePolySegmentArc; Seg.vx := MMsToCoord(22); Seg.vy := MMsToCoord(80);
                Seg.cx := MMsToCoord(22); Seg.cy := MMsToCoord(78); Seg.Radius := MMsToCoord(2);
                Seg.Angle1 := 90; Seg.Angle2 := 180; End;
      6: Begin Seg.Kind := ePolySegmentLine; Seg.vx := MMsToCoord(20); Seg.vy := MMsToCoord(78); End;
      7: Begin Seg.Kind := ePolySegmentArc; Seg.vx := MMsToCoord(20); Seg.vy := MMsToCoord(22);
                Seg.cx := MMsToCoord(22); Seg.cy := MMsToCoord(22); Seg.Radius := MMsToCoord(2);
                Seg.Angle1 := 180; Seg.Angle2 := 270; End;
    End;
    Board.BoardOutline.Segments[I] := Seg;
  End;
  Board.BoardOutline.Invalidate;
  Board.BoardOutline.Rebuild;
  Board.BoardOutline.Validate;
  R := Board.BoardOutline.BoundingRectangle;
  Escribir('contorno nuevo: ' + Mm(R.Left) + ' ' + Mm(R.Bottom) + ' ' + Mm(R.Right) + ' ' + Mm(R.Top) +
           ' puntos=' + IntToStr(Board.BoardOutline.PointCount));
  For I := 0 To Board.BoardOutline.PointCount - 1 Do
    Escribir('  seg ' + IntToStr(I) + ' kind=' + IntToStr(Board.BoardOutline.Segments[I].Kind) +
             ' v=' + Mm(Board.BoardOutline.Segments[I].vx) + ',' + Mm(Board.BoardOutline.Segments[I].vy));

  { texto }
  Txt := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
  Txt.Layer := eTopOverlay;
  Txt.XLocation := MMsToCoord(30);
  Txt.YLocation := MMsToCoord(70);
  Txt.Text := 'PRUEBA Rev 1.1';
  Txt.Size := MMsToCoord(1.0);
  Txt.Width := MMsToCoord(0.15);
  Txt.Rotation := 0;
  Board.AddPCBObject(Txt);
  R := Txt.BoundingRectangle;
  Escribir('texto bbox: ' + Mm(R.Left) + ' ' + Mm(R.Bottom) + ' ' + Mm(R.Right) + ' ' + Mm(R.Top) +
           ' x1..x2=' + Mm(Txt.X1Location) + '..' + Mm(Txt.X2Location));

  PCBServer.PostProcess;
  Board.ViewManager_FullUpdate;
  Ok := Doc.DoFileSave('PCB');
  Escribir('guardado: ' + BoolToStr(Ok));
  Escribir('fin');
End;
