import React from "react";
import { act, render } from "@testing-library/react";
import "@testing-library/jest-dom";

import { Provider } from "../ui/provider";
import Map from "../map";
import { toaster } from "@/components/ui/toaster";
import type { LayerToggleObjProps } from "../address-mapper";

const mockMapInstance = {
  touchZoomRotate: { disableRotation: jest.fn() },
  addControl: jest.fn(),
  on: jest.fn(),
  getCenter: jest.fn(() => ({ lng: 0, lat: 0 })),
  getZoom: jest.fn(() => 10),
  setConfigProperty: jest.fn(),
  setPadding: jest.fn(),
  getPadding: jest.fn(() => ({ top: 0, right: 0, bottom: 0, left: 0 })),
  easeTo: jest.fn(),
  loaded: jest.fn(() => false),
  resize: jest.fn(),
  getLayer: jest.fn(),
  setLayoutProperty: jest.fn(),
  addSource: jest.fn(),
  addLayer: jest.fn(),
  loadImage: jest.fn(),
  hasImage: jest.fn(() => false),
  addImage: jest.fn(),
};

jest.mock("mapbox-gl", () => {
  const Map = jest.fn(() => mockMapInstance);
  const Marker = jest.fn(() => ({
    setLngLat: jest.fn().mockReturnThis(),
    addTo: jest.fn().mockReturnThis(),
    remove: jest.fn(),
  }));
  class LngLat {
    constructor(
      public lng: number,
      public lat: number
    ) {}
  }
  const NavigationControl = jest.fn();

  return {
    __esModule: true,
    default: { Map, Marker, NavigationControl, accessToken: "" },
    LngLat,
  };
});

jest.mock("@/components/ui/toaster", () => ({
  toaster: {
    create: jest.fn(),
    isVisible: jest.fn(() => false),
  },
}));

jest.mock("../../../styles/resolve-color-token", () => ({
  resolveColorToken: jest.fn(() => "#0088cc"),
}));

const fc = {
  type: "FeatureCollection" as const,
  features: [],
};

const renderMap = (bottomPaddingRatio = 0) =>
  render(
    <Provider>
      <Map
        lon={-122.4}
        lat={37.8}
        address="123 Main St"
        softStoryData={fc}
        tsunamiData={fc}
        liquefactionData={fc}
        femaRiskData={fc}
        layerToggleObj={{ layerIds: [], toggleState: true }}
        bottomPaddingRatio={bottomPaddingRatio}
      />
    </Provider>
  );

describe("Map", () => {
  let mockResizeObserverCallback: ResizeObserverCallback;
  let mockObserve: jest.Mock;
  let mockDisconnect: jest.Mock;
  let originalResizeObserver: typeof window.ResizeObserver;
  let originalClientHeight: PropertyDescriptor | undefined;

  beforeEach(() => {
    process.env.NEXT_PUBLIC_MAPBOX_TOKEN = "test";
    jest.clearAllMocks();
    originalResizeObserver = window.ResizeObserver;
    originalClientHeight = Object.getOwnPropertyDescriptor(
      HTMLElement.prototype,
      "clientHeight"
    );
    Object.defineProperty(HTMLElement.prototype, "clientHeight", {
      configurable: true,
      get: () => 800,
    });
    mockObserve = jest.fn();
    mockDisconnect = jest.fn();

    window.ResizeObserver = class implements ResizeObserver {
      constructor(callback: ResizeObserverCallback) {
        mockResizeObserverCallback = callback;
      }

      observe = mockObserve;
      unobserve = jest.fn();
      disconnect = mockDisconnect;
    };
  });

  afterEach(() => {
    window.ResizeObserver = originalResizeObserver;
    if (originalClientHeight) {
      Object.defineProperty(
        HTMLElement.prototype,
        "clientHeight",
        originalClientHeight
      );
    } else {
      delete (HTMLElement.prototype as { clientHeight?: number }).clientHeight;
    }
  });

  it("observes the map container on mount", () => {
    renderMap();

    expect(mockObserve).toHaveBeenCalledTimes(1);
    expect(mockObserve).toHaveBeenCalledWith(expect.any(HTMLElement));
  });

  it("resizes the map when the container changes size", () => {
    renderMap();

    act(() => {
      mockResizeObserverCallback([], {} as ResizeObserver);
    });

    expect(mockMapInstance.resize).toHaveBeenCalledTimes(1);
  });

  it("disconnects the observer on unmount", () => {
    const { unmount } = renderMap();

    unmount();

    expect(mockDisconnect).toHaveBeenCalledTimes(1);
  });

  it("sets bottom padding from the container height on mount", () => {
    renderMap(0.5);

    expect(mockMapInstance.setPadding).toHaveBeenCalledWith({ bottom: 400 });
  });

  it("resizes and reapplies bottom padding when the container changes size", () => {
    renderMap(0.5);
    mockMapInstance.resize.mockClear();
    mockMapInstance.setPadding.mockClear();

    act(() => {
      mockResizeObserverCallback([], {} as ResizeObserver);
    });

    expect(mockMapInstance.resize).toHaveBeenCalledTimes(1);
    expect(mockMapInstance.setPadding).toHaveBeenCalledWith({ bottom: 400 });
  });

  it("pans with bottom padding when coordinates change", () => {
    const { rerender } = renderMap(0.5);

    rerender(
      <Provider>
        <Map
          lon={-122.5}
          lat={37.7}
          address="123 Main St"
          softStoryData={fc}
          tsunamiData={fc}
          liquefactionData={fc}
          femaRiskData={fc}
          layerToggleObj={{ layerIds: [], toggleState: true }}
          bottomPaddingRatio={0.5}
        />
      </Provider>
    );

    expect(mockMapInstance.easeTo).toHaveBeenCalledWith(
      expect.objectContaining({
        padding: { bottom: 400 },
        duration: 750,
      })
    );
  });

  it("sets zero bottom padding on mount", () => {
    renderMap(0);

    expect(mockMapInstance.setPadding).toHaveBeenCalledWith({ bottom: 0 });
  });

  it.each([
    { toggles: [], visibility: "visible" },
    { toggles: [false], visibility: "none" },
    { toggles: [false, true], visibility: "visible" },
  ])(
    "applies $visibility to the delayed tsunami hatch after toggles $toggles",
    ({ toggles, visibility }) => {
      const mapWithToggle = (layerToggleObj: LayerToggleObjProps) => (
        <Provider>
          <Map
            lon={-122.4}
            lat={37.8}
            address="123 Main St"
            softStoryData={fc}
            tsunamiData={fc}
            liquefactionData={fc}
            femaRiskData={fc}
            layerToggleObj={layerToggleObj}
          />
        </Provider>
      );
      const { rerender } = render(
        mapWithToggle({ layerIds: [], toggleState: true })
      );

      act(() => {
        const onLoad = mockMapInstance.on.mock.calls.find(
          ([event]) => event === "load"
        )![1];
        onLoad();
      });

      for (const toggleState of toggles) {
        rerender(
          mapWithToggle({
            layerIds: ["tsunamiLayer", "tsunamiInnerLayer"],
            toggleState,
          })
        );
      }
      // Another hazard's toggle must not overwrite the tsunami selection.
      rerender(
        mapWithToggle({ layerIds: ["femaRiskLayer"], toggleState: false })
      );
      mockMapInstance.setLayoutProperty.mockClear();

      act(() => {
        const onImageLoaded = mockMapInstance.loadImage.mock.calls[0][1];
        onImageLoaded(null, { width: 16, height: 16 });
      });

      expect(mockMapInstance.addLayer).toHaveBeenLastCalledWith(
        expect.objectContaining({ id: "tsunamiLayer" })
      );
      expect(mockMapInstance.setLayoutProperty).toHaveBeenCalledWith(
        "tsunamiLayer",
        "visibility",
        visibility
      );
    }
  );

  it("adds the hazard fills in back-to-front draw order", () => {
    renderMap();

    act(() => {
      const onLoad = mockMapInstance.on.mock.calls.find(
        ([event]) => event === "load"
      )![1];
      onLoad();
    });

    const addedIds = mockMapInstance.addLayer.mock.calls.map(
      ([layer]) => layer.id
    );

    // Mapbox draws later layers on top within a slot. The landslide fill has to
    // sit above the broad FEMA tint but below the liquefaction outlines and the
    // tsunami hatch, or it covers them.
    expect(addedIds).toEqual([
      "femaRiskLayer",
      "landslideLayer",
      "seismicBackgroundLayer",
      "seismicBorderOuterLayer",
      "seismicBorderInnerLayer",
      "tsunamiInnerLayer",
    ]);
  });

  it("loads the landslide layer from its static file", () => {
    renderMap();

    act(() => {
      const onLoad = mockMapInstance.on.mock.calls.find(
        ([event]) => event === "load"
      )![1];
      onLoad();
    });

    expect(mockMapInstance.addSource).toHaveBeenCalledWith("landslide", {
      type: "geojson",
      data: "/data/LandslideZone.geojson",
    });
  });

  it("shows a data load error when the landslide file fails to load", () => {
    jest.spyOn(console, "error").mockImplementation(() => {});
    renderMap();

    act(() => {
      const onLoad = mockMapInstance.on.mock.calls.find(
        ([event]) => event === "load"
      )![1];
      onLoad();
    });

    const onError = mockMapInstance.on.mock.calls.find(
      ([event]) => event === "error"
    )![1];
    act(() => {
      onError({ error: new Error("Not Found"), sourceId: "landslide" });
    });

    expect(toaster.create).toHaveBeenCalledWith(
      expect.objectContaining({
        id: "data-load-failed-landslide",
        title: "Data Load Error",
        description: "Landslide Zones: Not Found",
      })
    );
  });
});
