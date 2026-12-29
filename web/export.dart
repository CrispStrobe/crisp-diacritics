// Adapter compiled only for the optional Unicode export worker.
import 'dart:js_interop';

import 'package:crisp_diacritics/crisp_diacritics.dart';

@JS('createDiacritizer')
external set _createDiacritizer(JSFunction initializer);

@JS('createLatinToArabic')
external set _createLatinToArabic(JSFunction initializer);

JSFunction _read(JSUint8Array data) {
  final rules = Diacritizer.read(data.toDart);
  final hebrew = rules.script == MarkedScript.hebrew;

  final greek = rules.script == MarkedScript.greek;

  String convert(String text, JSArray<JSString> features) {
    final active = features.toDart.map((f) => f.toDart).toSet();
    return rules.convert(
      text,
      amount: active.contains(greek ? 'ss02' : 'ss01') ? Amount.reduced : Amount.full,
      options: {
        if (hebrew && active.contains('ss03')) MarkOption.knownWordsOnly,
        if (hebrew && active.contains('ss04')) MarkOption.divineNameBare,
        if (hebrew && active.contains('ss05')) MarkOption.dageshAndShinOnly,
        if (hebrew && active.contains('ss06')) MarkOption.mishnah,
        if (greek && active.contains('ss08')) MarkOption.bareWordsOnly,
        if (greek && active.contains('ss06')) MarkOption.acuteForGrave,
      },
    );
  }

  return convert.toJS;
}

JSFunction _readLatin(JSUint8Array data) {
  final reader = LatinToArabic.read(data.toDart);
  return ((String text) => reader.convert(text)).toJS;
}

void main() {
  _createDiacritizer = _read.toJS;
  _createLatinToArabic = _readLatin.toJS;
}
