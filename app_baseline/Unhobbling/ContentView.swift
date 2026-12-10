// Copyright © 2025 Josh Adams. All rights reserved.

import SwiftUI

struct ContentView: View {
  @State private var isShowingAbout = false

  var body: some View {
    NavigationStack {
      List(Fruit.allCases) { fruit in
        Text(fruit.label)
      }
      .accessibilityIdentifier("fruit_list")
      .navigationTitle(L.FruitList.title)
      .toolbar {
        ToolbarItem(placement: .topBarTrailing) {
          Button(L.About.button) {
            isShowingAbout = true
          }
          .accessibilityIdentifier("about_button")
        }
      }
      .sheet(isPresented: $isShowingAbout) {
        AboutView()
      }
    }
  }
}

#Preview {
  ContentView()
}
