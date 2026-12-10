// Copyright © 2026 Josh Adams. All rights reserved.

import SwiftUI

struct AboutView: View {
  @Environment(\.dismiss) private var dismiss

  var body: some View {
    NavigationStack {
      ScrollView {
        VStack(alignment: .leading, spacing: 16) {
          Text(L.About.title)
            .font(.title.bold())
            .accessibilityAddTraits(.isHeader)
          Text(L.About.text)
            .accessibilityIdentifier("about_text")
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
      }
      .toolbar {
        ToolbarItem(placement: .confirmationAction) {
          Button(L.About.done) {
            dismiss()
          }
          .accessibilityIdentifier("about_done")
        }
      }
    }
  }
}

#Preview {
  AboutView()
}
