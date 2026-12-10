// Copyright © 2026 Josh Adams. All rights reserved.

import Foundation

enum Fruit: CaseIterable, Identifiable {
  case avocado
  case banana
  case blueberries
  case cherries
  case coconut
  case grapes
  case greenApple
  case kiwi
  case lemon
  case lime
  case mango
  case melon
  case olive
  case orange
  case peach
  case pear
  case pineapple
  case redApple
  case strawberry
  case tomato
  case watermelon

  var id: Self {
    self
  }

  var name: String {
    switch self {
    case .avocado:
      L.Fruit.avocado
    case .banana:
      L.Fruit.banana
    case .blueberries:
      L.Fruit.blueberries
    case .cherries:
      L.Fruit.cherries
    case .coconut:
      L.Fruit.coconut
    case .grapes:
      L.Fruit.grapes
    case .greenApple:
      L.Fruit.greenApple
    case .kiwi:
      L.Fruit.kiwi
    case .lemon:
      L.Fruit.lemon
    case .lime:
      L.Fruit.lime
    case .mango:
      L.Fruit.mango
    case .melon:
      L.Fruit.melon
    case .olive:
      L.Fruit.olive
    case .orange:
      L.Fruit.orange
    case .peach:
      L.Fruit.peach
    case .pear:
      L.Fruit.pear
    case .pineapple:
      L.Fruit.pineapple
    case .redApple:
      L.Fruit.redApple
    case .strawberry:
      L.Fruit.strawberry
    case .tomato:
      L.Fruit.tomato
    case .watermelon:
      L.Fruit.watermelon
    }
  }

  var emoji: String {
    switch self {
    case .avocado:
      "🥑"
    case .banana:
      "🍌"
    case .blueberries:
      "🫐"
    case .cherries:
      "🍒"
    case .coconut:
      "🥥"
    case .grapes:
      "🍇"
    case .greenApple:
      "🍏"
    case .kiwi:
      "🥝"
    case .lemon:
      "🍋"
    case .lime:
      "🍋‍🟩"
    case .mango:
      "🥭"
    case .melon:
      "🍈"
    case .olive:
      "🫒"
    case .orange:
      "🍊"
    case .peach:
      "🍑"
    case .pear:
      "🍐"
    case .pineapple:
      "🍍"
    case .redApple:
      "🍎"
    case .strawberry:
      "🍓"
    case .tomato:
      "🍅"
    case .watermelon:
      "🍉"
    }
  }

  var label: String {
    "\(name) \(emoji)"
  }
}
